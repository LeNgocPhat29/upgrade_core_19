# Part of Odoo. See LICENSE file for full copyright and licensing details.

from functools import reduce
from operator import getitem

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import _


class IrActionsServer(models.Model):
    _inherit = "ir.actions.server"

    evaluation_type = fields.Selection(
        selection_add=[("ai_computed", "Update with AI")],
    )
    ai_update_prompt = fields.Html("AI Update Prompt", sanitize=True, sanitize_output_method="xml")
    update_field_name = fields.Char(related='update_field_id.name')
    update_field_relation = fields.Char(related="update_field_id.relation")
    update_field_type = fields.Selection(related='update_field_id.ttype')

    @api.constrains('evaluation_type', 'update_field_id', 'state')
    def _check_ai_evaluation_type(self):
        for action in self:
            if action.state == 'object_write' and action.evaluation_type == 'ai_computed' and not action.update_field_id.store:
                raise ValidationError(_("This field can not be computed with AI (not stored)."))

    def _run_action_object_write(self, eval_context=None):
        ai_actions = self.filtered(lambda a: a.evaluation_type == "ai_computed")
        if self - ai_actions:
            super(IrActionsServer, self - ai_actions)._run_action_object_write(eval_context)

        records = self._ai_get_records(eval_context)
        for action in ai_actions:
            field = action.update_field_id
            # resolve the target record(s) through update_path (e.g. 'partner_id.vat')
            relation_path = (action.update_path or field.name).split('.')[:-1]
            record_ids, target_ids = [], []
            for record in records:
                for target in reduce(getitem, relation_path, record):
                    record_ids.append(record.id)
                    target_ids.append(target.id)
            context_records = records.browse(record_ids).with_context(ai_fill_target_ids=tuple(target_ids))
            context_records._fill_ai_field(self.env[field.model]._fields.get(field.name), action.ai_update_prompt)
