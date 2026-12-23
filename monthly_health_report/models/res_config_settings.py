from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    health_report_recipients = fields.Char(
        "Health report recipients", config_parameter='monthly_health_report.recipients', help="Email addresses, separated by commas.")
