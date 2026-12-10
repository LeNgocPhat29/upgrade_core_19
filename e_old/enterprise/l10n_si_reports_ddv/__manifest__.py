# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Slovenia - DDV-O and DDV-KIR-KPR Reports',
    'version': '1.0',
    'category': 'Accounting/Localizations/Reporting',
    'description': """ Extra module for Slovenian reports """,
    'depends': [
        'l10n_si_reports',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/tax_report.xml',
        'wizard/ddv_reports_wizard_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'auto_install': True,
    'installable': True,
    'author': 'Odoo S.A.',
    'license': 'OEEL-1',
}
