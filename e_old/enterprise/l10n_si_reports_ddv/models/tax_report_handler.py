from lxml import etree

from odoo import _, models
from odoo.addons.account.tools import dict_to_xml


class L10n_SiReportHandler(models.AbstractModel):
    _name = 'l10n_si.tax.report.handler'
    _inherit = 'account.tax.report.handler'
    _description = 'Slovenian DDV Reports Custom Handler'

    def _custom_options_initializer(self, report, options, previous_options):
        super()._custom_options_initializer(report, options, previous_options=previous_options)

        options.setdefault('buttons', []).append({
            'name': _('XML - DDV-O'),
            'sequence': 30,
            'action': 'action_ddvo_xml_wizard',
            'file_export_type': _('XML'),
        })
        options.setdefault('buttons', []).append({
            'name': _('XML - DDV-KIR-KPR'),
            'sequence': 40,
            'action': 'action_ddv_kir_kpr_xml_wizard',
            'file_export_type': _('XML'),
        })

    def _get_filename_substring(self, options):
        companies = options['companies']
        company_name = f"_{companies[0]['name'].replace(' ', '_').lower()}" if companies and len(companies) == 1 else ""
        period_string = f"{options['date']['date_from']}_{options['date']['date_to']}"
        return f"{company_name}_{period_string}"

    def action_ddvo_xml_wizard(self, options, action_param=False):
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'l10n_si.ddv_tax_report.wizard',
            'views': [(self.env.ref('l10n_si_reports_ddv.ddvo_report_wizard_form').id, 'form')],
            'target': 'new',
            'name': _('DDV-O Report'),
            'context': {
                'options': options,
                'handler': self,
                'ddv': 'o',
            },
        }

    def export_ddvo_xml(self, options):
        report = self.env['account.report'].browse(options['report_id'])
        report_options = {**options, 'export_mode': 'file'}
        result = self._generate_ddvo_xml(report, report_options)
        return {
            'file_name': f"vat_return_ddv-o{self._get_filename_substring(options)}.xml",
            'file_content': result,
            'file_type': 'xml',
        }

    def action_ddv_kir_kpr_xml_wizard(self, options, action_param=False):
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'l10n_si.ddv_tax_report.wizard',
            'views': [(self.env.ref('l10n_si_reports_ddv.ddv_kir_kpr_report_wizard_form').id, 'form')],
            'target': 'new',
            'name': _('DDV-KIR-KPR Report'),
            'context': {
                'options': options,
                'handler': self,
                'ddv': 'k',
            },
        }

    def export_ddv_kir_kpr_xml(self, options):
        report = self.env['account.report'].browse(options['report_id'])
        report_options = {**options, 'export_mode': 'file'}
        result = self._generate_ddv_kir_kpr_xml(report, report_options)
        return {
            'file_name': f"vat_return_ddv-kir-kpr{self._get_filename_substring(options)}.xml",
            'file_content': result,
            'file_type': 'xml',
        }

    def _generate_ddvo_xml(self, report, options):
        data = options.get('wizard_values_ddvo', {})
        nsmap = {
            None: "http://edavki.durs.si/Documents/Schemas/DDV_O_11.xsd",
            'edp': "http://edavki.durs.si/Documents/Schemas/EDP-Common-1.xsd",
        }
        sender_company = report._get_sender_company_for_export(options)
        lines = report._get_lines(options)
        line_list = [
            '11', '11a', '12', '13', '14', '15', '21', '22', '22a', '23', '23a', '24', '24a', '24b', '24c', '25',
            '25a', '25b', '26', '31', '31a', '32', '32a', '33', '34', '35', '41', '42', '42a', '43', '51', '52'
        ]
        lines_dict = {}
        for item in lines:
            if (key := item['name'].split('.')[0]) in line_list:
                lines_dict['f' + key] = {'_text': item['columns'][0]['name']}
        document_node = {
            '_tag': 'Envelope',
            'edp:Header': {
                'edp:taxpayer': {
                    'edp:vatNumber': {'_text': sender_company.vat},
                    'edp:taxpayerType': {'_text': sender_company.l10n_si_taxpayer_type},
                    'edp:name': {'_text': sender_company.name},
                    'edp:address1': {'_text': sender_company.street},
                    'edp:address2': {'_text': sender_company.street2},
                    'edp:city': {'_text': sender_company.city},
                    'edp:postNumber': {'_text': sender_company.zip},
                    'edp:postName': {},
                    'edp:municipalityName': {},
                    'edp:birthDate': {},
                    'edp:maticnaStevilka': {'_text': sender_company.company_registry},
                    'edp:invalidskoPodjetje': {},
                    'edp:resident': {'_text': 'true' if sender_company.country_id.code == 'SI' else 'false'},
                    'edp:activityCode': {},
                    'edp:activityName': {},
                    'edp:countryID': {'_text': sender_company.country_id.code},
                    'edp:countryName': {'_text': sender_company.country_id.name},
                },
                'edp:domain': {'_text': sender_company.website},
            },
            'edp:Signatures': {'_empty': True},
            'body': {
                'edp:bodyContent': {'_empty': True},
                'DDV-O': {
                    'n_ddv': {'_text': sum(lines_dict.get(key, {'_text': 0.0})['_text'] for key in ['f22', 'f24', 'f24a', 'f25a'])},
                    'v_ddv': {'_text': sum(lines_dict.get(key, {'_text': 0.0})['_text'] for key in ['f21', 'f23', 'f23a', 'f25'])},
                    'z_ddv': {'_text': sum(lines_dict.get(key, {'_text': 0.0})['_text'] for key in ['f22a', 'f24b', 'f24c', 'f25b'])},
                    'taxPeriodStart': {'_text': options['date']['date_from']},
                    'taxPeriodEnd': {'_text': options['date']['date_to']},
                    'selfReport': {},
                    'depositAfterDeadLine': {},
                    'selfReportDoNotUseInstitute': {},
                    'idEvidenc': {'_text': data.get('id_evidence')},
                    'contactPersonFullName': {},
                    'contactPersonFullNumber': {},
                    'representedForeigner': {
                        'idNumber': {},
                        'name': {},
                        'address': {},
                    },
                    'f02': {'_text': data.get('tax_representative_vat')},
                    'f03': {'_text': 'true' if data['deductible_portion'] else 'false'},
                    'f04': {'_text': 'true' if data['refund_request'] else 'false'},
                    **lines_dict,
                },
            },
        }
        xml_etree = dict_to_xml(document_node, nsmap=nsmap)
        xml_content = etree.tostring(xml_etree, pretty_print=True, xml_declaration=True, encoding='UTF-8')
        return xml_content

    def _get_ddv_kir_kpr_move_values(self, report, options):
        # DDV-O tag: DDV-KIR-KPR tags
        map_sales_tags = {
            '11': ['P7'],
            '11a': ['P8'],
            '15': ['P9'],
            '12': ['P10', 'P11'],
            '13': ['P12'],
            '14': ['P13'],
            '21': ['P14'],
            '22': ['P15'],
            '22a': ['P16'],
            '23': ['P17'],
            '23a': ['P18'],
            '24': ['P19'],
            '24a': ['P20'],
            '24b': ['P21'],
            '24c': ['P22'],
            '25': ['P23'],
            '25a': ['P24'],
            '25b': ['P25'],
            '26': ['P26'],
            # None: ['P27'],
        }
        map_purchase_tags = {
            '31': ['P8'],
            '31a': ['P9'],
            '32': ['P10'],
            '32a': ['P11'],
            '34': ['P12', 'P15'],
            '35': ['P13', 'P16'],
            '33': ['P14'],
            # None: ['P17'],
            '41': ['P18'],
            '42': ['P19'],
            '42a': ['P20'],
            '43': ['P21'],
        }
        tag_list = {
            self.env.ref(f'l10n_si.tax_report_{key}_tag'): value for key, value in map_sales_tags.items()
        }
        tag_list.update({
            self.env.ref(f'l10n_si.tax_report_{key}_tag'): value for key, value in map_purchase_tags.items()
        })

        expressions = self.env['account.report.expression'].browse([tag.id for tag in tag_list])
        computed_data = next(iter(report._compute_expression_totals_for_each_column_group(expressions, options, groupby_to_expand="move_id").values()))

        move_ids = {
            move_id
            for totals in computed_data.values()
            for move_id, _value in totals['value']
        }
        moves = self.env['account.move'].browse(sorted(move_ids))

        res_lines = {
            move.id: {
                'move_id': move.id,
                'move_type': move.move_type,
                'move_invoice_date': move.invoice_date,
                'move_name': move.name,
                'move_date': move.date,
                'partner_name': move.commercial_partner_id.name,
                'partner_country_code': move.commercial_partner_id.country_id.code,
                'partner_vat': move.commercial_partner_id.vat,
            }
            for move in moves
        }
        for tag in tag_list:
            for move_value in computed_data.get(tag, {}).get('value'):
                line = res_lines[move_value[0]]
                ddvk_tags = {**map_sales_tags, **map_purchase_tags}.get(tag.formula.strip('-'), [])
                value = -move_value[1] if tag.formula[0] == '-' else move_value[1]
                for ddvk_tag in ddvk_tags:
                    line[ddvk_tag] = (line[ddvk_tag] + value) if ddvk_tag in line else value

        return list(res_lines.values())

    def _generate_ddv_kir_kpr_xml(self, report, options):
        data = options.get('wizard_values_ddv_kir_kpr', {})
        nsmap = {
            None: "http://edavki.durs.si/Documents/Schemas/DDV_KIR_KPR_1.xsd",
        }
        sender_company = report._get_sender_company_for_export(options)
        report_lines = self._get_ddv_kir_kpr_move_values(report, options)

        document_node = {
            '_tag': 'DDV_KIR_KPR',
            'Glava': {
                'TaxPayerID': {'_text': sender_company.vat[2:] if sender_company.vat and sender_company.vat[:2] == 'SI' else None},
                'TUJEC1': {'_text': sender_company.country_id.code},
                'TUJEC2': {'_text': sender_company.vat if sender_company.country_id.code != 'SI' else None},
                'OBDOBJE_OD': {'_text': options['date']['date_from']},
                'OBDOBJE_DO': {'_text': options['date']['date_to']},
                'KIR': False,
                'KPR': False,
                'VRACILO': {'_text': 'true' if data.get('refund_request') else 'false'},
                'ODBDELEZ': {'_text': 'true' if data.get('deductable_portion') else 'false'},
                'NACIN': {'_text': data.get('correction_method')},
                'INSPOS': {'_text': 'true' if data.get('insolvency') else 'false'},
                'PREDLODO': {'_text': 'true' if data.get('tax_authority_decision') else 'false'},
            },
            'Lista_KIR': {
                'KIR': [],
            },
            'Lista_KPR': {
                'KPR': [],
            },
        }

        # Fixing self-assessment taxes
        new_lines = []
        lines_to_trim = []
        for line in report_lines:
            if any(item in line for item in ['P23', 'P24', 'P25']):
                new_line = {'move_type': {'in_invoice': 'out_invoice', 'in_refund': 'out_refund'}[line['move_type']]}
                new_line.update({key: value for key, value in line.items() if key in [
                    'move_invoice_date', 'move_name', 'move_date', 'partner_name', 'partner_country_code', 'partner_vat'
                ]})
                new_line['P7'] = line.get('P8')
                new_line['P8'] = line.get('P9')
                new_line['P10'] = line.get('P10')
                new_line['P11'] = line.get('P11')
                new_line.update({key: value for key, value in line.items() if key in ['P23', 'P24', 'P25']})
                new_lines.append(new_line)
                lines_to_trim.append(line)
        for line in lines_to_trim:
            for key in ['P23', 'P24', 'P25']:
                if key in line:
                    del line[key]
        report_lines += new_lines

        num_kir = 1
        num_kpr = 1
        for line in report_lines:
            if line['move_type'] in ['out_invoice', 'out_refund']:
                line_dict = {
                    'ZAPST': False,
                    'OBDOBJE': {'_text': f"{options['date']['date_from'].split('-')[1]}{options['date']['date_to'].split('-')[1]}"},
                    'P2': {'_text': line['move_invoice_date']},
                    'P3': {'_text': line['move_name']},
                    'P4': {'_text': line['move_date']},
                    'P5': {'_text': line['partner_name']},
                    'P6': {'_text': line['partner_country_code']},
                    'P6DS': {'_text': line['partner_vat'][2:] if line.get('partner_vat') else None},
                }
            else:
                line_dict = {
                    'ZAPST': False,
                    'OBDOBJE': {'_text': f"{options['date']['date_from'].split('-')[1]}{options['date']['date_to'].split('-')[1]}"},
                    'P2': {'_text': line['move_invoice_date']},
                    'P3': {'_text': line['move_name']},
                    'P4': {'_text': line['move_date']},
                    'P5': {'_text': line['move_date']},
                    'P6': {'_text': line['partner_name']},
                    'P7': {'_text': line['partner_country_code']},
                    'P7DS': {'_text': line['partner_vat'][2:] if line.get('partner_vat') else None},
                }
            for tag in ['P7', 'P8', 'P9', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16',
                        'P17', 'P18', 'P19', 'P20', 'P21', 'P22', 'P23', 'P24', 'P25', 'P26', 'P27', 'P28']:
                if line.get(tag):
                    line_dict[tag] = {'_text': line[tag]}
            line_dict.update({
                'OBRAVNAVA': {'_text': '1'},
                'OBDOBJE88': {},
                'DAVEK88': {},
            })
            if line['move_type'] in ['out_invoice', 'out_refund']:
                line_dict['ZAPST'] = {'_text': num_kir}
                num_kir += 1
                document_node['Lista_KIR']['KIR'].append(line_dict.copy())
            elif line['move_type'] in ['in_invoice', 'in_refund']:
                line_dict['ZAPST'] = {'_text': num_kpr}
                num_kpr += 1
                document_node['Lista_KPR']['KPR'].append(line_dict.copy())
        if document_node['Lista_KIR']['KIR']:
            document_node['Glava']['KIR'] = {'_text': 'true'}
        if document_node['Lista_KPR']['KPR']:
            document_node['Glava']['KPR'] = {'_text': 'true'}

        xml_etree = dict_to_xml(document_node, nsmap=nsmap)
        xml_content = etree.tostring(xml_etree, pretty_print=True, xml_declaration=True, encoding='UTF-8')
        return xml_content
