from odoo import models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _get_followup_attachment(self):
        attachments = self.env['ir.attachment']
        for move in self:
            attachments += move.invoice_pdf_report_id or move.message_main_attachment_id
        return attachments
