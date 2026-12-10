from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    l10n_si_taxpayer_type = fields.Selection(
        string="Slovenian Taxpayer Type",
        selection=[
            ('FO', 'Natural person'),
            ('PO', 'Legal entity'),
            ('SP', 'Individual business')
        ],
        default='FO',
        )
