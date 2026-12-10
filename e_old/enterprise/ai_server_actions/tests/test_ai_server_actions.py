from unittest.mock import patch

from odoo.addons.ai.utils.llm_api_service import LLMApiService
from odoo.tests import TransactionCase


class TestAiServerActions(TransactionCase):
    def _mock_llm_api_get_token(self):
        def _mock_get_api_token(self):
            return "dummy"
        return patch.object(LLMApiService, '_get_api_token', _mock_get_api_token)

    def test_ai_server_action(self):
        def _mocked_llm_api_request(cls, method, endpoint, headers, body):
            self.assertEqual(body['input'][1]['content'][0]['text'], "Write 1337")
            return {'output': [{'type': 'message', 'content': [{'text': '{"value": "1337"}'}]}]}

        partner = self.env["res.partner"].create({"name": "Partner"})
        field = self.env["ir.model.fields"]._get(partner._name, "name").id
        action = self.env["ir.actions.server"].create(
            {
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "state": "object_write",
                "name": "Test",
                "evaluation_type": "ai_computed",
                "ai_update_prompt": "Write 1337",
                "update_field_id": field,
            },
        )

        with patch.object(LLMApiService, '_request', _mocked_llm_api_request), \
            self._mock_llm_api_get_token():
            action.with_context(active_model=partner._name, active_id=partner.id).run()

        self.assertEqual(partner.name, "1337")

    def test_ai_server_action_relation(self):
        """'Update with AI' on a field reached through a relation (e.g. 'Company > Name') must
        write on the related record, not on the triggering one."""
        def _mocked_llm_api_request(cls, method, endpoint, headers, body):
            self.assertEqual(body['input'][1]['content'][0]['text'], "Write New Co")
            return {'output': [{'type': 'message', 'content': [{'text': '{"value": "New Co"}'}]}]}

        company = self.env["res.company"].create({"name": "Old Co"})
        partner = self.env["res.partner"].create({"name": "Partner", "company_id": company.id})
        action = self.env["ir.actions.server"].create(
            {
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "state": "object_write",
                "name": "Test",
                "evaluation_type": "ai_computed",
                "ai_update_prompt": "Write New Co",
                "update_path": "company_id.name",
            },
        )

        with patch.object(LLMApiService, '_request', _mocked_llm_api_request), \
            self._mock_llm_api_get_token():
            action.with_context(active_model=partner._name, active_id=partner.id).run()

        self.assertEqual(company.name, "New Co")
        self.assertEqual(partner.name, "Partner")  # should not update the wrong model

    def test_ai_server_action_relation_unresolved(self):
        """No record on the other end of the relation: nothing to update, must not crash."""
        partner = self.env["res.partner"].create({"name": "Partner"})  # no company_id
        action = self.env["ir.actions.server"].create(
            {
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "state": "object_write",
                "name": "Test",
                "evaluation_type": "ai_computed",
                "ai_update_prompt": "Write New Co",
                "update_path": "company_id.name",  # attempt to update company field
            },
        )

        with self._mock_llm_api_get_token():
            action.with_context(active_model=partner._name, active_id=partner.id).run()

        self.assertEqual(partner.name, "Partner")

    def test_ai_server_action_relation_x2many(self):
        """'Update with AI' through a x2many relation must write on every related record."""
        def _mocked_llm_api_request(cls, method, endpoint, headers, body):
            return {'output': [{'type': 'message', 'content': [{'text': '{"value": "CEO"}'}]}]}

        parent = self.env["res.partner"].create({"name": "Parent Co", "is_company": True})
        children = self.env["res.partner"].create([
            {"name": "Alice", "parent_id": parent.id},
            {"name": "Bob", "parent_id": parent.id},
        ])
        action = self.env["ir.actions.server"].create(
            {
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "state": "object_write",
                "name": "Test",
                "evaluation_type": "ai_computed",
                "ai_update_prompt": "Write a job title",
                "update_path": "child_ids.function",
            },
        )

        with patch.object(LLMApiService, '_request', _mocked_llm_api_request), \
            self._mock_llm_api_get_token():
            action.with_context(active_model=parent._name, active_id=parent.id).run()

        self.assertEqual(children.mapped("function"), ["CEO", "CEO"])
        self.assertFalse(parent.function)
