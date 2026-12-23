from odoo import _, api, fields, models
from odoo.exceptions import UserError


class FiQuickstart(models.TransientModel):
    _name = 'fi.quickstart'
    _description = "Finnish quick start"

    company_id = fields.Many2one('res.company', required=True, readonly=True, default=lambda self: self.env.company)
    company_done = fields.Boolean(compute='_compute_steps')
    language_done = fields.Boolean(compute='_compute_steps')
    chart_done = fields.Boolean(compute='_compute_steps')
    reference_done = fields.Boolean(compute='_compute_steps')
    bank_done = fields.Boolean(compute='_compute_steps')
    einvoice_done = fields.Boolean(compute='_compute_steps')
    done_count = fields.Integer(compute='_compute_steps')

    def _compute_display_name(self):
        self.display_name = _("Finnish quick start")

    def _sale_journals(self):
        return self.env['account.journal'].search([('company_id', '=', self.company_id.id), ('type', '=', 'sale')])

    @api.depends('company_id')
    def _compute_steps(self):
        finnish = bool(self.env['res.lang'].search_count([('code', '=', 'fi_FI')]))
        for wizard in self:
            company, journals = wizard.company_id, wizard._sale_journals()
            bank_journals = self.env['account.journal'].search([('company_id', '=', company.id), ('type', '=', 'bank')])
            wizard.company_done = company.country_id.code == 'FI' and bool(company.vat)
            wizard.language_done = finnish
            wizard.chart_done = company.chart_template == 'fi'
            wizard.reference_done = bool(journals) and all(journal.invoice_reference_model == 'fi' for journal in journals)
            wizard.bank_done = bool(bank_journals.bank_account_id)
            wizard.einvoice_done = company.account_peppol_proxy_state in ('sender', 'smp_registration', 'receiver')
            wizard.done_count = sum((wizard.company_done, wizard.language_done, wizard.chart_done,
                                     wizard.reference_done, wizard.bank_done, wizard.einvoice_done))

    @api.model
    def action_open(self):
        return {
            'type': 'ir.actions.act_window', 'name': _("Finnish quick start"), 'res_model': self._name,
            'res_id': self.create({}).id, 'view_mode': 'form', 'target': 'main',
        }

    def action_company(self):
        return self.company_id.partner_id.action_ytj_lookup()

    def action_language(self):
        return self.env['ir.actions.act_window']._for_xml_id('base.action_view_base_language_install')

    def action_chart(self):
        """Load the Finnish accounts, but never over a company that already has bookkeeping."""
        self.ensure_one()
        if self.company_id.chart_template != 'fi':
            if self.company_id.root_id._existing_accounting():
                raise UserError(_("This company already has journal entries, so its chart of accounts cannot be replaced."))
            self.env['account.chart.template'].try_loading('fi', self.company_id)
        return self.action_open()

    def action_reference(self):
        self._sale_journals().write({'invoice_reference_model': 'fi', 'invoice_reference_type': 'invoice'})
        return self.action_open()

    def action_bank(self):
        return self.company_id.setting_init_bank_account_action()

    def action_einvoice(self):
        return self.env['res.config.settings'].create({'company_id': self.company_id.id}).action_open_peppol_form()
