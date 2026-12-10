import json

from odoo import fields, models


class L10nSiReportsDdvTaxReportWizard(models.TransientModel):
    _name = 'l10n_si.ddv_tax_report.wizard'
    _description = "Slovenian DDV Tax Report Wizard"

    id_evidence = fields.Char(string="Reference Document ID")
    tax_representative_vat = fields.Char(string="Representative's Tax Number")

    correction_method = fields.Selection(string="Correction Method", selection=[
        ('1', "Voluntary disclosure"),
        ('2', "Application for submission after the expiry of the prescribed time limit"),
        ('3', "I don't wish to apply the voluntary disclosure")]
    )
    insolvency = fields.Boolean(string="Insolvency proceedings")
    tax_authority_decision = fields.Boolean(string="Submission based on a decision of the tax authority")

    deductible_portion = fields.Boolean(string="Deductible Portion")
    refund_request = fields.Boolean(string="Request Refund Excess")

    def generate_report(self):
        options = self.env.context['options']
        options.update({'wizard_values_ddvo': {
            'id_evidence': self.id_evidence,
            'tax_representative_vat': self.tax_representative_vat,
            'deductible_portion': self.deductible_portion,
            'refund_request': self.refund_request,
        }})
        return {
            'type': 'ir_actions_account_report_download',
            'data': {
                'model': self.env.context.get('model'),
                'options': json.dumps(options),
                'file_generator': {'o': 'export_ddvo_xml', 'k': 'export_ddv_kir_kpr_xml'}[self.env.context['ddv']],
            },
        }

    def attach_report(self):
        options = self.env.context['options']
        options.update({
            'wizard_values_ddvo': {
                'id_evidence': self.id_evidence,
                'tax_representative_vat': self.tax_representative_vat,
                'deductible_portion': self.deductible_portion,
                'refund_request': self.refund_request,
            },
            'wizard_values_ddv_kir_kpr': {
                'refund_request': self.refund_request,
                'deductible_portion': self.deductible_portion,
                'correction_method': self.correction_method,
                'insolvency': self.insolvency,
                'tax_authority_decision': self.tax_authority_decision,
            }
        })
        handler_id = self.env.context.get('handler')
        return_id = self.env['account.return'].browse(self.env.context.get('return'))
        return_id._add_attachment(self.env[handler_id].export_ddvo_xml(options))
        return_id._add_attachment(self.env[handler_id].export_ddv_kir_kpr_xml(options))
        if return_id.type_id.states_workflow == 'generic_state_review':
            return return_id._mark_completed()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': self.env._("Checks Validated"),
                'message': self.env._("Closing entry posted and lock date applied."),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
