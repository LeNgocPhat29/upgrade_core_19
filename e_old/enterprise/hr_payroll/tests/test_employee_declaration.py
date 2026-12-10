# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestEmployeeDeclaration(TransactionCase):

    def test_gc_orphan_declarations(self):
        """The autovacuum deletes the declarations whose sheet or sheet model is gone, and only those."""
        Declaration = self.env['hr.payroll.employee.declaration']
        employee = self.env['hr.employee'].create({'name': 'Declared Employee'})
        kept_sheet, removed_sheet = self.env['res.partner'].create([{'name': 'Kept Sheet'}, {'name': 'Removed Sheet'}])
        kept = Declaration.create({'employee_id': employee.id, 'res_model': 'res.partner', 'res_id': kept_sheet.id})
        orphan = Declaration.create({'employee_id': employee.id, 'res_model': 'res.partner', 'res_id': removed_sheet.id})
        # the declarations of a sheet model removed by an upgrade
        removed_model = Declaration.create({'employee_id': employee.id, 'res_model': 'x_removed.sheet', 'res_id': kept_sheet.id})
        removed_sheet.unlink()

        Declaration._gc_orphan_declarations()
        self.assertTrue(kept.exists())
        self.assertFalse(orphan.exists())
        self.assertFalse(removed_model.exists())
