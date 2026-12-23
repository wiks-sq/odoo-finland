from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ..models import ytj_api

MAX_RESULTS = 20


class YtjLookup(models.TransientModel):
    _name = 'ytj.lookup'
    _description = "Finnish company lookup"

    query = fields.Char("Business ID or name")
    partner_id = fields.Many2one('res.partner', "Contact to update", readonly=True)
    line_ids = fields.One2many('ytj.lookup.line', 'lookup_id', "Companies", readonly=True)
    message = fields.Char(readonly=True)

    def action_search(self):
        self.ensure_one()
        query = (self.query or '').strip()
        if len(query) < 3:
            raise UserError(_("Type a business ID, or at least three letters of the name."))
        try:
            companies, total = ytj_api.search(query, self.env['res.partner']._ytj_language())
        except ytj_api.YtjError as error:
            raise UserError(_("The company register did not answer. Try again in a moment.")) from error
        companies.sort(key=lambda company: (company['state'] == 'ceased', not company['name'].lower().startswith(query.lower())))
        self.line_ids.unlink()
        self.write({
            'line_ids': [fields.Command.create(company) for company in companies[:MAX_RESULTS]],
            'message': _("No company found.") if not companies else
                       _("Showing %(shown)s of %(total)s. Type more of the name to narrow it down.", shown=MAX_RESULTS, total=total)
                       if total > MAX_RESULTS else False,
        })
        return {
            'type': 'ir.actions.act_window', 'name': _("Finnish company lookup"), 'res_model': self._name,
            'res_id': self.id, 'view_mode': 'form', 'target': 'new',
        }


class YtjLookupLine(models.TransientModel):
    _name = 'ytj.lookup.line'
    _description = "Finnish company lookup result"

    lookup_id = fields.Many2one('ytj.lookup', required=True, ondelete='cascade')
    business_id = fields.Char("Business ID")
    name = fields.Char()
    street = fields.Char()
    street2 = fields.Char()
    zip = fields.Char()
    city = fields.Char()
    website = fields.Char()
    industry = fields.Char()
    vat_registered = fields.Boolean("VAT")
    prepayment_registered = fields.Boolean("Prepayment register")
    state = fields.Selection([
        ('active', "Active"), ('reorganisation', "In reorganisation"), ('liquidation', "In liquidation"),
        ('bankrupt', "Bankrupt"), ('ceased', "Ceased"),
    ], "Status")

    def action_select(self):
        """Update the contact the lookup was opened from. Without one, open the existing customer or create a new one."""
        self.ensure_one()
        partner = self.lookup_id.partner_id or self._find_partner()
        if self.lookup_id.partner_id or not partner:
            company = {name: self[name] or '' for name in (
                'business_id', 'name', 'street', 'street2', 'zip', 'city', 'website')}
            company['vat_registered'] = self.vat_registered
            values = partner._ytj_values(company)
            if partner:
                partner.write(values)
            else:
                partner = partner.create(values)
        return {'type': 'ir.actions.act_window', 'res_model': 'res.partner', 'res_id': partner.id, 'view_mode': 'form'}

    @api.model
    def _registry_domain(self, business_id):
        if 'company_registry' in self.env['res.partner']._fields:
            return [('company_registry', 'in', [business_id, business_id.replace('-', '')])]
        return []

    def _find_partner(self):
        digits = self.business_id.replace('-', '')
        Partner = self.env['res.partner']
        partner = Partner.search([('vat', '=', f'FI{digits}'), ('parent_id', '=', False)], limit=1)
        domain = self._registry_domain(self.business_id)
        if not partner and domain:
            partner = Partner.search([*domain, ('parent_id', '=', False)], limit=1)
        elif not partner:
            same_name = Partner.search([('name', '=', self.name), ('parent_id', '=', False)])
            partner = same_name.filtered(lambda p: (p.additional_identifiers or {}).get('FI_EN') == digits)[:1]
        return partner
