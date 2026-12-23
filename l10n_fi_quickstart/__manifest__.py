{
    'name': "Finnish Quick Start",
    'version': '19.0.1.0.0',
    'summary': "Suomi-aloituspaketti: Finnish company details, accounts, reference numbers, bank and e-invoicing on one page",
    'author': "Wikssq",
    'website': "https://github.com/wiks-sq/odoo-finland",
    'category': 'Accounting/Localizations',
    'license': 'LGPL-3',
    'depends': ['l10n_fi', 'l10n_fi_ytj_lookup', 'account_peppol'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/fi_quickstart_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
}
