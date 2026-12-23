import logging
import shutil
from datetime import timedelta

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import config, email_normalize_all, human_size

_logger = logging.getLogger(__name__)

PERIOD_DAYS = 31
RANK = {'skipped': -1, 'ok': 0, 'warning': 1, 'error': 2}
COLOURS = {'skipped': '#666666', 'ok': '#1e7e4f', 'warning': '#9a6200', 'error': '#b3261e'}


class HealthReport(models.Model):
    _name = 'health.report'
    _description = "Health report"
    _order = 'create_date desc, id desc'
    _rec_name = 'create_date'

    line_ids = fields.One2many('health.report.line', 'report_id', "Checks", readonly=True)
    status = fields.Selection([('ok', "Healthy"), ('warning', "Needs a look"), ('error', "Needs fixing")], readonly=True)
    database_bytes = fields.Float(readonly=True)
    file_bytes = fields.Float(readonly=True)
    sent_to = fields.Char(readonly=True)

    # ---- checks: each returns (title, status, plain-language detail) ----

    def _checks(self):
        return [self._check_jobs, self._check_mail, self._check_errors, self._check_disk, self._check_growth,
                self._check_modules, self._check_users]

    def _names(self, records, limit=5):
        names = ", ".join(records[:limit].mapped('display_name'))
        return _("%(names)s and %(count)s more", names=names, count=len(records) - limit) if len(records) > limit else names

    def _check_jobs(self):
        title, now = _("Scheduled jobs"), fields.Datetime.now()
        jobs = self.env['ir.cron'].search([])
        failing = jobs.filtered('failure_count')
        late = jobs.filtered(lambda job: job.nextcall < now - timedelta(days=1)) - failing
        # Odoo switches a job off by itself when it keeps failing, and clears its failure count
        stopped = self.env['ir.cron'].search([('active', '=', False), ('lastcall', '>=', now - timedelta(days=45))])
        details = []
        if stopped:
            details.append(_("Switched off, although used in the last 45 days: %s.", self._names(stopped)))
        if failing:
            details.append(_("Failing: %s.", self._names(failing)))
        if late:
            details.append(_("Over a day late: %s.", self._names(late)))
        if details:
            return title, 'error' if failing or late else 'warning', " ".join(details)
        return title, 'ok', _("All %s jobs run on time.", len(jobs))

    def _check_mail(self):
        title, now = _("Outgoing email"), fields.Datetime.now()
        Mail = self.env['mail.mail']
        failed = Mail.search_count([('state', '=', 'exception'), ('create_date', '>=', now - timedelta(days=PERIOD_DAYS))])
        # A mail with a later scheduled date is waiting on purpose
        stuck = Mail.search_count([('state', '=', 'outgoing'), ('create_date', '<', now - timedelta(hours=2)),
                                   '|', ('scheduled_date', '=', False), ('scheduled_date', '<', now - timedelta(hours=2))])
        if failed or stuck:
            return title, 'error' if stuck else 'warning', _(
                "%(failed)s failed in the last %(days)s days, %(stuck)s waiting for over two hours.", failed=failed, days=PERIOD_DAYS, stuck=stuck)
        return title, 'ok', _("No failed or stuck messages.")

    def _check_errors(self):
        title = _("Error log")
        since = fields.Datetime.now() - timedelta(days=PERIOD_DAYS)
        count = self.env['ir.logging'].search_count([
            ('type', '=', 'server'), ('level', 'in', ['ERROR', 'CRITICAL']), ('create_date', '>=', since)])
        if count:
            return title, 'warning', _("%(count)s errors in the last %(days)s days. See Settings > Technical > Logging.",
                                       count=count, days=PERIOD_DAYS)
        if not config.get('log_db'):
            return title, 'skipped', _("This server does not save its log to the database (log_db is off).")
        return title, 'ok', _("No errors in the last %s days.", PERIOD_DAYS)

    def _check_disk(self):
        title = _("Disk space")
        usage = shutil.disk_usage(config['data_dir'])
        free = usage.free / usage.total
        status = 'error' if free < 0.05 else 'warning' if free < 0.15 else 'ok'
        return title, status, _("%(free)s free of %(total)s (%(percent)s%%) where the files are stored.",
                                free=human_size(usage.free), total=human_size(usage.total), percent=round(free * 100))

    def _check_growth(self):
        title = _("Size")
        self.env.cr.execute("SELECT pg_database_size(current_database()), "
                            "(SELECT COALESCE(SUM(size), 0) FROM (SELECT MAX(file_size) AS size FROM ir_attachment "
                            "WHERE store_fname IS NOT NULL GROUP BY store_fname) files)")
        self.database_bytes, self.file_bytes = self.env.cr.fetchone()
        text = _("Database %(database)s, files %(files)s.", database=human_size(self.database_bytes), files=human_size(self.file_bytes))
        previous = self.search([('id', '!=', self.id), ('database_bytes', '>', 0)], limit=1)
        if previous:
            change = self.database_bytes + self.file_bytes - previous.database_bytes - previous.file_bytes
            text += " " + _("Change since %(date)s: %(sign)s%(size)s.", date=fields.Date.to_string(previous.create_date),
                            sign="-" if change < 0 else "+", size=human_size(abs(change)))
        return title, 'ok', text

    def _check_modules(self):
        title = _("Apps")
        pending = self.env['ir.module.module'].search([('state', 'in', ('to install', 'to upgrade', 'to remove'))])
        if pending:
            return title, 'error', _("An installation or upgrade was left unfinished: %s.", self._names(pending))
        return title, 'ok', _("No unfinished installations or upgrades.")

    def _check_users(self):
        title = _("Users")
        users = self.env['res.users'].search([('share', '=', False)])
        since = fields.Datetime.now() - timedelta(days=90)
        unused = users.filtered(lambda user: (user.login_date or user.create_date) < since)
        admins = users.filtered(lambda user: user.has_group('base.group_system'))
        text = _("Users: %(users)s, of them administrators: %(admins)s.", users=len(users), admins=len(admins))
        if unused:
            return title, 'warning', text + " " + _("Not signed in for 90 days: %s.", self._names(unused))
        return title, 'ok', text

    # ---- running and sending ----

    @api.model
    def _run(self):
        report = self.create({})
        lines = []
        for check in report._checks():
            try:
                with self.env.cr.savepoint():
                    title, status, detail = check()
            except Exception:  # one broken check must not hide the others
                _logger.exception("Health check %s failed", check.__name__)
                title, status, detail = check.__name__.removeprefix('_check_'), 'warning', _("This check could not be run. See the server log.")
            lines.append(fields.Command.create({'name': title, 'status': status, 'detail': detail}))
        report.line_ids = lines
        report.status = max(report.line_ids.mapped('status'), key=RANK.get)
        return report

    def _body(self):
        self.ensure_one()
        labels = dict(self.line_ids._fields['status']._description_selection(self.env))
        rows = Markup().join(
            Markup('<tr><td style="padding:10px 12px 10px 0;border-top:1px solid #ddd;vertical-align:top"><b>%s</b></td>'
                   '<td style="padding:10px 12px 10px 0;border-top:1px solid #ddd;vertical-align:top;white-space:nowrap;color:%s">%s</td>'
                   '<td style="padding:10px 0;border-top:1px solid #ddd">%s</td></tr>')
            % (line.name, COLOURS[line.status], labels[line.status], line.detail)
            for line in self.line_ids.sorted(lambda line: -RANK[line.status]))
        return Markup('<div style="font-family:Arial,sans-serif;font-size:14px;color:#222;max-width:680px">'
                      '<h2 style="margin:0 0 4px">%s</h2><p style="margin:0 0 16px;color:%s"><b>%s</b></p>'
                      '<table style="border-collapse:collapse;width:100%%">%s</table></div>') % (
            _("Health report for %s", self.env.company.name), COLOURS[self.status], labels[self.status], rows)

    @api.model
    def _recipients(self):
        parameters = self.env['ir.config_parameter'].sudo()
        get = parameters.get_str if hasattr(parameters, 'get_str') else parameters.get_param  # renamed in Odoo 20
        return email_normalize_all(get('monthly_health_report.recipients') or '')

    def action_send(self):
        self.ensure_one()
        recipients = self._recipients()
        if not recipients:
            raise UserError(_("Add the recipients first: Settings > General Settings > Health report."))
        labels = dict(self._fields['status']._description_selection(self.env))
        self.env['mail.mail'].sudo().create({
            'subject': _("Health report, %(company)s: %(status)s", company=self.env.company.name, status=labels[self.status]),
            'email_to': ",".join(recipients), 'body_html': self._body(), 'auto_delete': True,
        })
        self.sent_to = ", ".join(recipients)

    @api.model
    def _cron_monthly(self):
        report = self.with_context(lang=self.env.company.partner_id.lang or self.env.lang)._run()
        if self._recipients():
            report.action_send()

    @api.model
    def action_run_now(self):
        report = self._run()
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'res_id': report.id, 'view_mode': 'form'}


class HealthReportLine(models.Model):
    _name = 'health.report.line'
    _description = "Health report check"

    report_id = fields.Many2one('health.report', required=True, ondelete='cascade', index=True)
    name = fields.Char("Check")
    status = fields.Selection([('skipped', "Not checked"), ('ok', "Healthy"), ('warning', "Needs a look"), ('error', "Needs fixing")])
    detail = fields.Text()
