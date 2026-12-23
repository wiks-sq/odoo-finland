from odoo import _, api, models

from . import ytj_api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _ytj_values(self, company):
        """Turn a register entry into field values. Only a VAT-registered company gets a VAT number."""
        values = {
            'is_company': True,
            'name': company['name'],
            'country_id': self.env.ref('base.fi').id,
            **{field: company[field] for field in ('street', 'street2', 'zip', 'city')},
        }
        digits = company['business_id'].replace('-', '')
        values['vat'] = f'FI{digits}' if company['vat_registered'] else False
        if 'company_registry' in self._fields:  # up to Odoo 19
            values['company_registry'] = company['business_id']
        else:  # from Odoo 20 on, with the key Odoo itself uses for the Finnish business ID
            values['additional_identifiers'] = {**(self.additional_identifiers or {}), 'FI_EN': digits}
        if company['website'] and not self.website:
            values['website'] = company['website']
        return values

    @api.depends('additional_identifiers')
    def _compute_is_company(self):
        """From Odoo 20 on, only contacts with a VAT number count as companies by default. A Finnish business ID
        is enough too: small companies are often not VAT registered. Not used up to Odoo 19."""
        super()._compute_is_company()
        for partner in self:
            if partner.commercial_partner_id == partner and (partner.additional_identifiers or {}).get('FI_EN'):
                partner.is_company = True

    def _ytj_language(self):
        return (self.env.lang or 'fi')[:2]

    @api.onchange('vat')
    def _onchange_vat_ytj(self):
        """Typing a Finnish business ID on a new contact without a name fills in the company."""
        text = (self.vat or '').strip().upper()
        finnish = text.startswith('FI') or '-' in text or self.country_id.code == 'FI'
        if self.name or not finnish or not ytj_api.parse_business_id(text):
            return None
        try:
            companies = ytj_api.search(text, self._ytj_language(), timeout=4)[0]
        except ytj_api.YtjError:
            return None  # the user can still type the details in
        if not companies:
            return None
        self.update(self._ytj_values(companies[0]))
        if companies[0]['state'] != 'active':
            states = dict(self.env['ytj.lookup.line']._fields['state']._description_selection(self.env))
            return {'warning': {'title': _("Check this company"),
                                'message': _("The register says: %s", states[companies[0]['state']])}}
        return None

    def action_ytj_lookup(self):
        self.ensure_one()
        registry = self.company_registry if 'company_registry' in self._fields else (self.additional_identifiers or {}).get('FI_EN')
        query = next((value for value in (self.vat, registry) if ytj_api.parse_business_id(value)), self.name)
        return self.env['ytj.lookup'].create({'partner_id': self.id, 'query': query}).action_search()
