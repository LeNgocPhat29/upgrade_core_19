# Part of Odoo. See LICENSE file for full copyright and licensing details.
from collections import defaultdict

from odoo import api, models
from odoo.tools import float_compare


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        res = super().button_validate()
        delivered_moves_per_receipt_move = {}
        for picking in self:
            # Only deliveries leaving the company feed the other company's receipt
            if not picking.sale_id or picking.picking_type_code not in ('outgoing', 'dropship') or not picking.location_dest_id._is_outgoing():
                continue
            company_rec = self.env['res.company']._find_company_from_partner(picking.sudo().sale_id.partner_id.id)
            if company_rec and company_rec.intercompany_sync_delivery_receipt:
                # Fetch linked Sale Order
                sale_order = picking.sale_id
                purchase_order = self.env['purchase.order'].sudo().search([('name', '=', sale_order.client_order_ref), ('company_id', '=', company_rec.id)])
                # Find corresponding receipt in other company
                receipts = purchase_order.picking_ids.filtered(lambda p: p.picking_type_code in ('incoming', 'dropship'))
                if not receipts:
                    continue
                purchase_line_per_sale_line = self._match_purchase_lines(sale_order, purchase_order)
                delivered_moves_per_sale_line_product = sale_order.picking_ids.move_ids.filtered(
                    lambda m: m.state == 'done' and (m.location_id._is_outgoing() or m.location_dest_id._is_outgoing())
                ).grouped(lambda m: (m.sale_line_id, m.product_id))
                for move in picking.move_ids:
                    if move.state != 'done' or move.product_id.company_id:
                        continue
                    purchase_line = purchase_line_per_sale_line.get(move.sale_line_id)
                    if not purchase_line:
                        continue
                    for receipt_move in purchase_line.move_ids:
                        if (
                            receipt_move.picking_id in receipts
                            and receipt_move.product_id == move.product_id
                            and receipt_move.state not in ('done', 'cancel')
                            and not receipt_move.picked
                        ):
                            delivered_moves_per_receipt_move[receipt_move] = delivered_moves_per_sale_line_product[move.sale_line_id, move.product_id]
                            break
        move_line_ids_to_delete = []
        move_line_vals_to_create = []
        for receipt_move, delivered_moves in delivered_moves_per_receipt_move.items():
            move_line_ids_to_delete.extend(receipt_move.move_line_ids.ids)
            move_line_vals_to_create.extend(self._prepare_move_lines(delivered_moves, receipt_move))
        self.env['stock.move.line'].browse(move_line_ids_to_delete).sudo().unlink()
        if move_line_vals_to_create:
            new_lines = self.env['stock.move.line'].sudo().create(move_line_vals_to_create)
            new_lines._apply_putaway_strategy()
        return res

    # TODO: remove in master
    @api.model
    def _find_corresponding_move(self, move_orig, candidate_pickings):
        price_precision = self.env["decimal.precision"].precision_get("Product Price")
        assigned_move_ids = self.env.context.get("assigned_move_ids", set())
        skip_price_check = self.env.context.get("skip_price_check", False)
        for receipt_move in candidate_pickings.move_ids:
            if receipt_move.id in assigned_move_ids or receipt_move.picked or not receipt_move.purchase_line_id:
                continue
            purchase_price = receipt_move.purchase_line_id.price_unit or 0.0
            converted_sale_price = move_orig.sale_line_id.product_uom_id._compute_price(
                move_orig.sale_line_id.price_unit or 0.0, receipt_move.purchase_line_id.product_uom_id
            )
            if (
                receipt_move.product_id == move_orig.product_id
                and receipt_move.product_uom == move_orig.product_uom
                and (
                    skip_price_check
                    or float_compare(purchase_price, converted_sale_price, precision_digits=price_precision) == 0
                )
            ):
                assigned_move_ids.add(receipt_move.id)
                return receipt_move
        return False

    @api.model
    def _match_purchase_lines(self, sale_order, purchase_order):
        """ Pair each sale line with the purchase line generated from it, on product and price. """
        price_precision = self.env["decimal.precision"].precision_get("Product Price")
        purchase_lines_per_product = purchase_order.order_line.grouped('product_id')
        purchase_line_per_sale_line = {}
        for skip_price_check in (False, True):
            for sale_line in sale_order.order_line:
                # Only lines delivered from stock have moves to pair
                if sale_line.qty_delivered_method != 'stock_move' or sale_line in purchase_line_per_sale_line:
                    continue
                for purchase_line in purchase_lines_per_product.get(sale_line.product_id, []):
                    if not skip_price_check:
                        sale_price = sale_line.product_uom_id._compute_price(sale_line.price_unit, purchase_line.product_uom_id)
                        if float_compare(purchase_line.price_unit, sale_price, precision_digits=price_precision):
                            continue
                    purchase_line_per_sale_line[sale_line] = purchase_line
                    # A purchase line is paired with one sale line only
                    purchase_lines_per_product[sale_line.product_id] -= purchase_line
                    break
        return purchase_line_per_sale_line

    @api.model
    def _prepare_move_lines(self, delivery_move, receipt_move):
        """ Mirror what company A shipped for the receipt move's line and company B has not received yet. """
        uom = receipt_move.product_uom
        remaining_qty = 0.0
        remaining_qty_per_lot = defaultdict(float)
        delivered_lot_location_per_lot_name = {}
        for move in delivery_move.sorted(lambda m: (m.date, m.id), reverse=True):
            # Goods coming back to company A no longer travel to company B
            sign = -1 if move.location_id._is_outgoing() else 1
            # Inter-company transit to itself is a dropship through a third company, unless it returns one
            if move.location_id._is_outgoing() and move.location_dest_id._is_outgoing():
                sign = -1 if move._is_return() else 1
            for move_line in move.move_line_ids:
                quantity = sign * move_line.product_uom_id._compute_quantity(move_line.quantity, uom)
                remaining_qty += quantity
                remaining_qty_per_lot[move_line.lot_id.name] += quantity
                if sign > 0:
                    delivered_lot_location_per_lot_name.setdefault(move_line.lot_id.name, (move_line.lot_id, move_line.location_dest_id))
        for received_move in receipt_move.purchase_line_id.move_ids:
            if received_move.state != 'done' or received_move.product_id != receipt_move.product_id:
                continue
            # A return through the transit takes the same path as the move it returns
            if received_move.location_id == received_move.location_dest_id == receipt_move.location_id:
                sign = -1 if received_move._is_return() else 1
            elif received_move.location_id == receipt_move.location_id:
                sign = 1
            elif received_move.location_dest_id == receipt_move.location_id:
                sign = -1
            else:
                continue
            for move_line in received_move.move_line_ids:
                quantity = sign * move_line.product_uom_id._compute_quantity(move_line.quantity, uom)
                remaining_qty -= quantity
                remaining_qty_per_lot[move_line.lot_id.name or move_line.lot_name] -= quantity
        # Lots received under another name cannot be matched, so the most recently shipped lots are kept first
        move_lines_vals = []
        for lot_name, (lot, location) in delivered_lot_location_per_lot_name.items():
            quantity = min(remaining_qty_per_lot[lot_name], remaining_qty)
            if uom.compare(quantity, 0) <= 0:
                continue
            ml_vals = receipt_move._prepare_move_line_vals(quantity=0)
            # Receive the goods from where they were delivered when both companies can use that location
            if not location.company_id and location._child_of(receipt_move.location_id):
                ml_vals['location_id'] = location.id
            if lot:
                ml_vals['lot_name'] = lot.name
                if not lot.company_id:
                    ml_vals['lot_id'] = lot.id
            ml_vals['quantity'] = quantity
            move_lines_vals.append(ml_vals)
            remaining_qty -= quantity
        return move_lines_vals
