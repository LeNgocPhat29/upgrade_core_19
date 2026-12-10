from odoo import Command, fields
from odoo.addons.account_reports.tests.common import TestAccountReportsCommon
from odoo.tests import tagged
from odoo.tools import misc


@tagged('post_install_l10n', 'post_install', '-at_install')
class TestL10nSiDvvoXml(TestAccountReportsCommon):

    @classmethod
    @TestAccountReportsCommon.setup_country('si')
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.partner_id.write({
            'street': "Slovenian Street 1",
            'zip': "1234",
            'city': "Slovenian City",
            'country_id': cls.env.ref('base.si').id,
            'vat': "SI12345679"
        })
        cls.partner_a.write({
            'country_id': cls.env.ref('base.si').id,
            'vat': "SI10000003"
        })
        cls.partner_b.write({
            'country_id': cls.env.ref('base.be').id,
            'vat': "BE0477472701"
        })

    def prepare_moves(self, date_invoice):
        moves_vals = []
        purchase_taxes = [self.env['account.chart.template'].ref(item) for item in [
            'gd_taxp_2',
            'gd_taxp_3',
            'gd_taxp_nr_1',
            'gd_taxp_nr_2',
            'gd_taxp_st_1',
            'gd_taxp_st_2',
            'gd_taxe_in_95_no_service_1',
            'gd_taxe_in_22_no_service_1',
        ]]
        for i, tax in enumerate(purchase_taxes):
            for partner in (self.partner_a, self.partner_b):
                moves_vals += [
                    {
                        'move_type': 'in_invoice',
                        'partner_id': partner.id,
                        'invoice_date': date_invoice,
                        'date': date_invoice,
                        'invoice_line_ids': [Command.create({
                            'name': f'test {tax.amount}',
                            'quantity': 1,
                            'price_unit': 10 + 1 * i,
                            'tax_ids': [Command.set(tax.ids)],
                        })],
                    },
                ]
        sales_taxes = [self.env['account.chart.template'].ref(item) for item in [
            'gd_taxr_2',
            'gd_taxr_3',
            'gd_taxe_out_0_no_no_1',
            'gd_taxe_out_0_eu_goods_1',
            'gd_taxe_out_0_eu_goods_3',
            'gd_taxe_out_22_no_service_1',
            'gd_taxe_out_22_no_no_1',
            'gd_taxe_out_5_no_no_1',
        ]]
        for i, tax in enumerate(sales_taxes):
            for partner in (self.partner_a, self.partner_b):
                moves_vals += [
                    {
                        'move_type': 'out_invoice',
                        'partner_id': partner.id,
                        'invoice_date': date_invoice,
                        'date': date_invoice,
                        'invoice_line_ids': [Command.create({
                            'name': f'test {tax.amount}',
                            'quantity': 1,
                            'price_unit': 10 + 1 * i,
                            'tax_ids': [Command.set(tax.ids)],
                        })],
                    },
                ]

        moves = self.env['account.move'].create(moves_vals)
        moves.action_post()

    def test_ddvo_report(self):
        date_invoice = '2022-07-01'
        self.prepare_moves(date_invoice)

        report = self.env.ref('l10n_si.tax_report')
        options = self._generate_options(report, fields.Date.from_string('2022-01-01'), fields.Date.from_string('2022-12-31'))
        options['wizard_values_ddvo'] = {
            'id_evidence': False,
            'tax_representative_vat': False,
            'deductible_portion': False,
            'refund_request': False,
        }
        content = self.env['l10n_si.tax.report.handler'].export_ddvo_xml(options)['file_content']

        with misc.file_open(f'addons/{self.test_module}/tests/test_files/test_ddvo_report.xml', 'rb') as file:
            expected_content = file.read()
        self.assertXmlTreeEqual(
            self.get_xml_tree_from_string(content),
            self.get_xml_tree_from_string(expected_content),
        )

    def test_ddv_kip_kpr_report(self):
        date_invoice = '2022-07-01'
        self.prepare_moves(date_invoice)

        report = self.env.ref('l10n_si.tax_report')
        options = self._generate_options(report, fields.Date.from_string('2022-01-01'), fields.Date.from_string('2022-12-31'))
        options['wizard_values_ddv_kir_kpr'] = {
            'refund_request': False,
            'deductible_portion': False,
            'consideration_method': False,
            'insolvency': False,
            'tax_authority_decision': False,
        }
        content = self.env['l10n_si.tax.report.handler'].export_ddv_kir_kpr_xml(options)['file_content']

        with misc.file_open(f'addons/{self.test_module}/tests/test_files/test_ddv_kir_kpr_report.xml', 'rb') as file:
            expected_content = file.read()
        self.assertXmlTreeEqual(
            self.get_xml_tree_from_string(content),
            self.get_xml_tree_from_string(expected_content),
        )
