from unittest.mock import Mock, patch

import requests

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

from ..models import ytj_api


def entry(register, kind, end=None):
    return {'register': register, 'type': kind, **({'endDate': end} if end else {})}


def company(business_id='0112038-9', name="Testi Oy", **extra):
    return {
        'businessId': {'value': business_id},
        'names': [{'name': "Vanha Oy", 'type': '1', 'endDate': '2001-01-01'}, {'name': "Apunimi", 'type': '3'}, {'name': name, 'type': '1'}],
        'website': {'url': 'www.example.com'},
        'mainBusinessLine': {'descriptions': [{'languageCode': '1', 'description': "Ohjelmistot"}, {'languageCode': '3', 'description': "Software"}]},
        'companySituations': [],
        'registeredEntries': [entry('6', '80'), entry('5', '55')],
        'addresses': [{'type': 1, 'street': "Karakaari", 'buildingNumber': '7', 'entrance': 'B', 'apartmentNumber': '12', 'postCode': '02610',
                       'postOffices': [{'city': 'ESBO', 'languageCode': '2'}, {'city': 'ESPOO', 'languageCode': '1'}]}],
        'tradeRegisterStatus': '1', 'status': '2', **extra,
    }


@tagged('post_install', '-at_install')
class TestYtj(TransactionCase):

    def register(self, *companies, total=None):
        response = Mock(json=lambda: {'totalResults': len(companies) if total is None else total, 'companies': list(companies)})
        return patch.object(ytj_api.requests, 'get', return_value=response)

    def business_id(self, partner):
        return partner.company_registry if 'company_registry' in partner._fields else (partner.additional_identifiers or {}).get('FI_EN')

    def test_business_id_check(self):
        for text in ('0112038-9', '01120389', 'FI01120389', ' fi 0112038-9 ', '112038-9'):
            self.assertEqual(ytj_api.parse_business_id(text), '0112038-9', text)
        for text in ('0112038-8', '1234567-2', 'Nokia', '', None, '0112038-9x', 'SE01120389'):
            self.assertIsNone(ytj_api.parse_business_id(text), text)

    def test_parsing(self):
        result = ytj_api.parse_company(company(), 'sv')
        self.assertEqual((result['name'], result['street'], result['zip'], result['city']), ("Testi Oy", "Karakaari 7 B 12", '02610', "Esbo"))
        self.assertEqual((result['state'], result['vat_registered'], result['prepayment_registered']), ('active', True, True))
        self.assertEqual(result['website'], 'https://www.example.com')
        shouting = {'type': 1, 'street': "RANTATIE", 'buildingNumber': '12', 'entrance': 'B'}
        self.assertEqual(ytj_api.parse_company(company(addresses=[shouting]))['street'], "Rantatie 12 B")
        box = {'type': 2, 'postOfficeBox': '226', 'postCode': '00045', 'co': "Matti", 'postOffices': []}
        result = ytj_api.parse_company(company(addresses=[box], website=None, registeredEntries=[entry('6', '80', '2020-01-01')]))
        self.assertEqual((result['street'], result['street2'], result['city']), ("PL 226", "c/o Matti", ''))
        self.assertFalse(result['vat_registered'] or result['prepayment_registered'])

    def test_company_states(self):
        self.assertEqual(ytj_api.parse_company(company(companySituations=[{'type': 'KONK'}]))['state'], 'bankrupt')
        self.assertEqual(ytj_api.parse_company(company(companySituations=[{'type': 'SANE', 'endDate': '2020-01-01'}]))['state'], 'active')
        self.assertEqual(ytj_api.parse_company(company(endDate='2024-01-01', tradeRegisterStatus='4'))['state'], 'ceased')

    def test_typing_a_business_id_fills_the_contact(self):
        with self.register(company()), Form(self.env['res.partner'].with_context(default_is_company=True)) as form:
            form.vat = 'FI01120389'
            self.assertEqual((form.name, form.street, form.city, form.country_id.code), ("Testi Oy", "Karakaari 7 B 12", "Espoo", 'FI'))
        partner = form.record
        self.assertEqual(partner.vat, 'FI01120389')
        self.assertIn(self.business_id(partner), ('0112038-9', '01120389'))

    def test_typing_never_overwrites_or_blocks(self):
        with self.register(company()) as get:
            form = Form(self.env['res.partner'].with_context(default_is_company=True))
            form.name = "Oma nimi"
            form.vat = 'FI01120389'
            self.assertEqual(form.name, "Oma nimi")
            get.assert_not_called()
        with patch.object(ytj_api.requests, 'get', side_effect=requests.Timeout), self.assertLogs(ytj_api._logger, 'WARNING'):
            form = Form(self.env['res.partner'].with_context(default_is_company=True))
            form.vat = 'FI01120389'
            self.assertFalse(form.name)

    def test_search_and_create_then_reuse(self):
        lookup = self.env['ytj.lookup'].create({'query': "testi"})
        with self.register(company('1946409-1', "Muu Testi Oy", endDate='2020-01-01'), company()):
            lookup.action_search()
        self.assertEqual(lookup.line_ids.mapped('name'), ["Testi Oy", "Muu Testi Oy"], "active first")
        action = lookup.line_ids[0].action_select()
        partner = self.env['res.partner'].browse(action['res_id'])
        self.assertEqual((partner.name, partner.vat, partner.is_company), ("Testi Oy", 'FI01120389', True))
        partner.phone = "040 1234567"
        self.assertEqual(lookup.line_ids[0].action_select()['res_id'], partner.id, "no duplicate")

    def test_company_without_vat_is_found_again(self):
        lookup = self.env['ytj.lookup'].create({'query': "0112038-9"})
        with self.register(company(registeredEntries=[])):
            lookup.action_search()
        partner = self.env['res.partner'].browse(lookup.line_ids.action_select()['res_id'])
        self.assertFalse(partner.vat)
        self.assertTrue(partner.is_company)
        self.assertEqual(lookup.line_ids.action_select()['res_id'], partner.id)

    def test_update_existing_contact_keeps_other_fields(self):
        partner = self.env['res.partner'].create({'name': "Testi", 'is_company': True, 'website': 'https://oma.example.com', 'phone': '09 1'})
        with self.register(company()):
            action = partner.action_ytj_lookup()
        lookup = self.env['ytj.lookup'].browse(action['res_id'])
        lookup.line_ids.action_select()
        self.assertEqual((partner.name, partner.vat, partner.website, partner.phone), ("Testi Oy", 'FI01120389', 'https://oma.example.com', '09 1'))

    def test_errors_and_empty(self):
        lookup = self.env['ytj.lookup'].create({'query': "ab"})
        with self.assertRaises(UserError):
            lookup.action_search()
        lookup.query = "testi"
        for bad in (Mock(json=Mock(side_effect=ValueError)), Mock(json=lambda: {'code': 1}), Mock(raise_for_status=Mock(side_effect=requests.HTTPError))):
            with patch.object(ytj_api.requests, 'get', return_value=bad), self.assertLogs(ytj_api._logger, 'WARNING'), self.assertRaises(UserError):
                lookup.action_search()
        with self.register():
            lookup.action_search()
        self.assertTrue(lookup.message)
        with self.register(*[company() for _i in range(100)], total=518):
            lookup.action_search()
        self.assertEqual(len(lookup.line_ids), 20)
        self.assertIn('518', lookup.message)

    def test_access(self):
        user = new_test_user(self.env, 'ytj_basic', groups='base.group_user')
        with self.assertRaises(AccessError):
            self.env['ytj.lookup'].with_user(user).create({'query': "testi"})
        manager = new_test_user(self.env, 'ytj_manager', groups='base.group_user,base.group_partner_manager')
        with self.register(company()):
            lookup = self.env['ytj.lookup'].with_user(manager).create({'query': "testi"})
            lookup.action_search()
        self.assertTrue(lookup.line_ids.action_select()['res_id'])
