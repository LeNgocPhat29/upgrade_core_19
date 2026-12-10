from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Update SAF-T tax codes for domestic trade, and tvatine, tvati_extra taxes
    for company in env['res.company'].search([('chart_template', '=', 'ro'), ('parent_id', '=', False)]):
        Template = env['account.chart.template'].with_company(company)
        Template._load_data({'account.tax': Template._get_ro_saft_account_tax()})
