# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import datetime

from odoo import Command
from odoo.tests import new_test_user
from odoo.addons.base.tests.common import BaseCommon


class TestTaskCalendar(BaseCommon):

    def test_plan_task_with_employee_calendar_as_project_user(self):
        planner = new_test_user(self.env, login='project_planner', groups='project.group_project_user', tz='UTC')
        calendar = self.env['resource.calendar'].with_context(tz='UTC').create({
            'name': 'Monday afternoon',
            'attendance_ids': [Command.create({
                'name': 'Monday afternoon',
                'dayofweek': '0',
                'day_period': 'afternoon',
                'hour_from': 13,
                'hour_to': 17,
            })],
        })
        employee = self.env['hr.employee'].create({
            'name': 'Project planner',
            'user_id': planner.id,
            'tz': 'UTC',
            'date_version': '2025-01-01',
            'contract_date_start': '2025-01-01',
            'resource_calendar_id': calendar.id,
        })
        self.assertFalse(employee.version_id.with_user(planner).has_access('read'))

        project = self.env['project.project'].create({'name': 'Project'})
        task = self.env['project.task'].create({
            'name': 'Task to plan',
            'project_id': project.id,
            'user_ids': [Command.link(planner.id)],
            'allocated_hours': 2,
        })
        task.with_user(planner).with_context(task_calendar_plan_full_day=True, tz='UTC').plan_task_in_calendar({
            'planned_date_begin': '2025-05-12 00:00:00',
            'date_deadline': '2025-05-12 23:59:59',
        })

        self.assertEqual(task.planned_date_begin, datetime(2025, 5, 12, 13))
        self.assertEqual(task.date_deadline, datetime(2025, 5, 12, 15))
