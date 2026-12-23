from collections import namedtuple
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

from ..models import health_report

Usage = namedtuple('Usage', 'total used free')


@tagged('post_install', '-at_install')
class TestHealthReport(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Report = self.env['health.report']
        self.now = fields.Datetime.now()
        self.env['ir.cron'].search([]).write({'nextcall': self.now + timedelta(days=1)})
        self.env['ir.cron'].with_context(active_test=False).search([('active', '=', False)]).write({'lastcall': False})
        self.cron = self.env.ref('monthly_health_report.ir_cron_monthly')

    def line(self, name):
        return self.Report._run().line_ids.filtered(lambda line: line.name == name)

    def test_healthy(self):
        report = self.Report._run()
        self.assertEqual(len(report.line_ids), 7)
        self.assertEqual(self.line("Scheduled jobs").status, 'ok')
        self.assertGreater(report.database_bytes, 0)

    def test_jobs(self):
        self.cron.failure_count = 2
        line = self.line("Scheduled jobs")
        self.assertEqual(line.status, 'error')
        self.assertIn(self.cron.display_name, line.detail)
        self.cron.write({'failure_count': 0, 'nextcall': self.now - timedelta(days=2)})
        self.assertIn("late", self.line("Scheduled jobs").detail)
        self.cron.write({'active': False, 'lastcall': self.now - timedelta(days=8)})
        line = self.line("Scheduled jobs")
        self.assertEqual(line.status, 'warning')
        self.assertIn("Switched off", line.detail)

    def test_mail(self):
        Mail = self.env['mail.mail']
        Mail.search([]).unlink()
        waiting, planned, failed = Mail.create([
            {'state': 'outgoing'}, {'state': 'outgoing', 'scheduled_date': self.now + timedelta(days=2)}, {'state': 'exception'}])
        self.assertEqual(self.line("Outgoing email").status, 'warning')
        self.env.flush_all()
        self.env.cr.execute("UPDATE mail_mail SET create_date = %s WHERE id IN %s", (self.now - timedelta(hours=5), (waiting.id, planned.id)))
        self.env.invalidate_all()
        line = self.line("Outgoing email")
        self.assertEqual(line.status, 'error')
        self.assertIn("1 failed", line.detail)
        self.assertIn("1 waiting", line.detail, "a mail scheduled for later is not stuck")

    def test_errors(self):
        with patch.dict(health_report.config.options, {'log_db': False}):
            self.assertEqual(self.line("Error log").status, 'skipped')
            self.assertIn("Not checked", self.Report._run()._body())
        self.env['ir.logging'].create({'name': 'x', 'type': 'server', 'level': 'ERROR', 'message': 'x', 'path': 'x', 'func': 'x', 'line': '1'})
        self.assertEqual(self.line("Error log").status, 'warning')

    def test_disk(self):
        for free, status in ((50, 'ok'), (10, 'warning'), (3, 'error')):
            with patch.object(health_report.shutil, 'disk_usage', return_value=Usage(100, 100 - free, free)):
                self.assertEqual(self.line("Disk space").status, status)

    def test_growth_compares_with_previous(self):
        first = self.Report._run()
        first.database_bytes -= 5 * 1024 * 1024
        self.assertIn("+5.00 Mb", self.line("Size").detail)

    def test_one_broken_check_does_not_stop_the_rest(self):
        with patch.object(type(self.Report), '_check_mail', autospec=True, side_effect=ValueError) as broken, mute_logger(health_report.__name__):
            broken.__name__ = '_check_mail'
            report = self.Report._run()
        self.assertEqual(len(report.line_ids), 7)
        self.assertIn("could not be run", report.line_ids.filtered(lambda line: line.name == 'mail').detail)

    def test_sending(self):
        with self.assertRaises(UserError):
            self.Report._run().action_send()
        settings = self.env['res.config.settings'].create({'health_report_recipients': 'Anna <anna@example.com>, it@example.com, rubbish'})
        settings.execute()
        self.env.company.name = "A <b>& Co"
        before = self.env['mail.mail'].search([])
        self.Report._cron_monthly()
        mail = self.env['mail.mail'].search([]) - before
        self.assertEqual(mail.email_to, 'anna@example.com,it@example.com')
        self.assertIn("A &lt;b&gt;&amp; Co", mail.body_html)

    def test_only_administrators(self):
        user = new_test_user(self.env, 'health_basic', groups='base.group_user')
        with self.assertRaises(AccessError):
            self.Report.with_user(user).action_run_now()
