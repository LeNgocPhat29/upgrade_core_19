from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    l10n_si_taxpayer_type = fields.Selection(related='company_id.l10n_si_taxpayer_type', readonly=False)
