from odoo import models


class L10nSiAccountReturn(models.Model):
    _inherit = 'account.return'

    def _proceed_with_locking(self, options_to_inject=None):
        super()._proceed_with_locking(options_to_inject=options_to_inject)
        return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'l10n_si.ddv_tax_report.wizard',
                'views': [(self.env.ref('l10n_si_reports_ddv.ddv_return_report_wizard_form').id, 'form')],
                'target': 'new',
                'name': 'DDV Reports',
                'context': {
                    'options': {**self._get_closing_report_options(), **(options_to_inject or {}), 'export_mode': 'file'},
                    'handler': 'l10n_si.tax.report.handler',
                    'return': self.id,
                },
            }
