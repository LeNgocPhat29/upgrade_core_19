from odoo import api, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _should_ignore_backorders(self):
        return super()._should_ignore_backorders() and not any(move.sale_line_id.is_rental for move in self.move_ids)

    def _compute_location_id(self):
        super()._compute_location_id()

        if not self.move_ids.sale_line_id._are_rental_pickings_enabled():
            return

        for picking in self:
            if picking.picking_type_id.code == 'outgoing' \
                and any(move.sale_line_id.is_rental for move in picking.move_ids):
                picking.location_dest_id = picking.company_id.rental_loc_id

    @api.depends('location_id')
    def _compute_show_lots_text(self):
        super()._compute_show_lots_text()
        for picking in self:
            # A serial leaving the Rental location already exists
            if picking.show_lots_text and picking.location_id == picking.company_id.rental_loc_id:
                picking.show_lots_text = False
