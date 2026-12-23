{
    'name': "Finnish Company Lookup (Y-tunnus / YTJ)",
    'version': '19.0.1.0.0',
    'summary': "Yritystietojen haku: fill in Finnish customers from the official company register by Y-tunnus or name",
    'author': "Wikssq",
    'website': "https://github.com/wiks-sq/odoo-finland",
    'category': 'Sales/CRM',
    'license': 'LGPL-3',
    'depends': ['contacts'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/ytj_lookup_views.xml',
        'views/res_partner_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
}
