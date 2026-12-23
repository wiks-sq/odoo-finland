{
    'name': "Monthly Health Report",
    'version': '19.0.1.0.0',
    'summary': "Failed scheduled jobs, stuck emails, errors, disk space and growth in one plain-language monthly email",
    'author': "Wikssq",
    'website': "https://github.com/wiks-sq/odoo-finland",
    'category': 'Administration',
    'license': 'LGPL-3',
    'depends': ['mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'views/health_report_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
}
