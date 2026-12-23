from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestQuickstart(TransactionCase):

    def setUp(self):
        super().setUp()
        self.company = self.env['res.company'].create({'name': "Testi Oy", 'country_id': self.env.ref('base.fi').id})
        self.env.user.company_ids += self.company
        self.env = self.env(context={**self.env.context, 'allowed_company_ids': self.company.ids})
        self.wizard = self.env['fi.quickstart'].create({})

    def _reopened(self, action):
        return self.env['fi.quickstart'].browse(action['res_id'])

    def test_steps(self):
        self.assertEqual(self.wizard.company_id, self.company)
        self.assertFalse(self.wizard.company_done)
        self.company.vat = 'FI01120389'
        wizard = self._reopened(self.wizard.action_chart())
        self.assertTrue(wizard.chart_done)
        self.assertTrue(wizard.company_done)
        self.assertEqual(self.company.chart_template, 'fi')
        wizard = self._reopened(wizard.action_reference())
        self.assertTrue(wizard.reference_done)
        self.assertFalse(wizard.bank_done)
        self.assertFalse(wizard.einvoice_done)

    def test_invoice_gets_a_valid_finnish_reference(self):
        self.wizard.action_chart()
        self.wizard.action_reference()
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.env['res.partner'].create({'name': "Asiakas"}).id,
            'invoice_date': '2026-12-01', 'invoice_line_ids': [(0, 0, {'name': "Työ", 'price_unit': 100, 'tax_ids': self.company.account_sale_tax_id.ids})]})
        invoice.action_post()
        digits = invoice.payment_reference.replace(' ', '')
        weights = [(7, 3, 1)[i % 3] for i in range(len(digits) - 1)]
        total = sum(int(d) * w for d, w in zip(reversed(digits[:-1]), weights))
        self.assertEqual(int(digits[-1]), -total % 10)
        self.assertAlmostEqual(invoice.amount_tax, 25.5)

    def test_existing_bookkeeping_is_never_replaced(self):
        self.env['account.chart.template'].try_loading('generic_coa', self.company)
        self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.env['res.partner'].create({'name': "Asiakas"}).id,
            'invoice_date': '2026-12-01', 'invoice_line_ids': [(0, 0, {'name': "Työ", 'price_unit': 100})]}).action_post()
        with self.assertRaises(UserError):
            self.wizard.action_chart()
        self.assertEqual(self.company.chart_template, 'generic_coa')

    def test_buttons_open_something(self):
        self.assertEqual(self.wizard.action_language()['res_model'], 'base.language.install')
        self.wizard.action_chart()
        self.assertEqual(self.wizard.action_bank()['res_model'], 'account.setup.bank.manual.config')
        self.assertEqual(self.wizard.action_einvoice()['res_model'], 'peppol.registration')
