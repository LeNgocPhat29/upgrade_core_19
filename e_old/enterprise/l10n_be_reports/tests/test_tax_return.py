from freezegun import freeze_time
from unittest.mock import patch
from odoo.tests import tagged
from odoo.addons.account_reports.tests.common import TestAccountReportsCommon
from odoo import Command


@tagged('post_install_l10n', 'post_install', '-at_install')
class TestBEReportAccountReturn(TestAccountReportsCommon):

    @classmethod
    @TestAccountReportsCommon.setup_country('be')
    def setUpClass(cls):
        super().setUpClass()
        cls.be_vat_return_type = cls.env.ref('l10n_be_reports.be_vat_return_type')

        cls.startClassPatcher(freeze_time('2024-01-16'))

        with cls._patch_returns_generation():
            cls.env.company.account_opening_date = '2024-01-01'

    @classmethod
    def _patch_returns_generation(cls):
        def patched_generate_all_returns(account_return_type, country_code, main_company, tax_unit=None):
            cls.be_vat_return_type._try_create_returns_for_fiscal_year(main_company, tax_unit)

        return patch.object(cls.registry['account.return.type'], '_generate_all_returns', patched_generate_all_returns)

    def test_be_vat_return_check_intervat_validation(self):
        """ Ensures the check 'Intervat Validation' is generated and fails if failed controls occurs on the tax report"""
        first_return = self.env['account.return'].search([
            ('date_from', '=', '2023-12-01'),
            ('date_to', '=', '2023-12-31'),
            ('type_id', '=', self.be_vat_return_type.id),
        ])

        first_return.refresh_checks()
        self.assertFalse(first_return.check_ids.filtered(lambda c: c.code == 'be_vat_compliance'))

        default_number_of_test = len(first_return.check_ids)
        be_vat_report = self.be_vat_return_type.report_id
        tax_tags = be_vat_report.line_ids.expression_ids._get_matching_tags()[0]

        # Setting the tax tag '00' in credit results in a negative amount on the tax report, leading to a failed check
        move = self.env['account.move'].create([{
            'move_type': 'entry',
            'date': '2023-12-31',
            'line_ids': [
                Command.create({
                    'debit': 0.0,
                    'credit': 100.0,
                    'account_id': self.company_data['default_account_expense'].id,
                }),
                Command.create({
                    'debit': 100.0,
                    'credit': 0.0,
                    'account_id': self.company_data['default_account_revenue'].id,
                    'tax_tag_ids': tax_tags.ids,
                }),
            ],
        }])
        move.action_post()

        first_return.refresh_checks()
        self.assertEqual(len(first_return.check_ids), default_number_of_test + 1)
        self.assertEqual(first_return.check_ids.filtered(lambda c: c.code == 'be_vat_compliance').result, 'anomaly')

    def test_be_vat_return_tax_grid_61_and_62(self):
        self.company_data['company'].update({
            'vat': 'BE0475646428',
            'email': 'someone@example.com',
            'phone': '+3200000000',
        })
        first_return = self.env['account.return'].search([
            ('date_from', '=', '2023-12-01'),
            ('date_to', '=', '2023-12-31'),
            ('type_id', '=', self.be_vat_return_type.id),
        ])

        tax_tag_to_pay_to_state, tax_tag_to_get_from_state = self.env['account.account.tag'].search([
            ('name', 'in', ('61', '62')),
            ('country_id.code', '=', 'BE')
        ], order='name')

        move = self.env['account.move'].create([{
            'move_type': 'entry',
            'date': '2023-12-15',
            'line_ids': [
                Command.create({
                    'debit': 0.0,
                    'credit': 100.0,
                    'account_id': self.company_data['default_account_expense'].id,
                    'tax_tag_ids': tax_tag_to_pay_to_state.ids,
                }),
                Command.create({
                    'debit': 100.0,
                    'credit': 0.0,
                    'account_id': self.company_data['default_account_payable'].id,
                }),
            ]
        }, {
            'move_type': 'entry',
            'date': '2023-12-15',
            'line_ids': [
                Command.create({
                    'debit': 25.0,
                    'credit': 0.0,
                    'account_id': self.company_data['default_account_payable'].id,
                    'tax_tag_ids': tax_tag_to_get_from_state.ids,
                }),
                Command.create({
                    'debit': 0.0,
                    'credit': 25.0,
                    'account_id': self.company_data['default_account_expense'].id,
                }),
            ],
        }])
        move._post()
        with self.allow_pdf_render():
            wizard_id = first_return.action_validate(bypass_failing_tests=True)
            self.env['l10n_be_reports.vat.return.lock.wizard'].browse(wizard_id['res_id']).action_proceed_with_locking()

        payable_accounts, receivable_accounts = first_return._get_tax_closing_payable_and_receivable_accounts()
        self.assertEqual(
            first_return._evaluate_period_amount_to_pay_from_tax_closing_accounts(payable_accounts, receivable_accounts),
            75.0,
        )
