# Copyright (c) 2026, Gemini AI and Contributors
# License: MIT License. See license.txt

import unittest
from unittest.mock import patch, MagicMock

import frappe
from frappe.utils import getdate, today, add_days

# Assume erpnext.projects.dashboard.project_dashboard is the module to test
# For testing purposes, we'll import the function directly
from erpnext.projects.dashboard.project_dashboard import get_project_dashboard_data


class TestProjectDashboard(unittest.TestCase):

	@patch("erpnext.projects.dashboard.project_dashboard.frappe")
	def test_get_project_dashboard_data_happy_path(self, mock_frappe):
		# Mock Project document
		mock_project_doc = MagicMock()
		mock_project_doc.name = "PROJ-001"
		mock_project_doc.project_name = "Website Redesign"
		mock_project_doc.status = "Open"
		mock_project_doc.expected_end_date = "2026-04-15"
		mock_project_doc.actual_end_date = None
		mock_project_doc.percent_complete = 50.0
		mock_project_doc.total_costing_amount = 10000.0
		mock_project_doc.total_billable_amount = 8000.0
		mock_project_doc.total_purchase_cost = 2000.0
		mock_project_doc.gross_margin = 6000.0
		mock_project_doc.per_gross_margin = 75.0

		# Mock Task data for drill-down
		mock_task1 = MagicMock()
		mock_task1.name = "TASK-001"
		mock_task1.subject = "Design mockups"
		mock_task1.status = "Completed"
		mock_task1.progress = 100
		mock_task1.exp_end_date = "2026-04-01"
		mock_task2 = MagicMock()
		mock_task2.name = "TASK-002"
		mock_task2.subject = "Develop frontend"
		mock_task2.status = "Working"
		mock_task2.progress = 50
		mock_task2.exp_end_date = "2026-04-20"
		mock_project_doc.recent_tasks = [mock_task1, mock_task2]

		mock_frappe.get_doc.return_value = mock_project_doc

		# Mock Timesheet Detail query for total hours
		mock_timesheet_detail_qb = MagicMock()
		mock_timesheet_detail_qb.select.return_value.where.return_value.run.return_value = [
			{"total_hours": 120.5}
		]
		mock_frappe.qb.DocType.return_value = MagicMock() # Mock DocType
		mock_frappe.qb.from_.return_value = mock_timesheet_detail_qb

		# Mock Frappe utils for date handling
		mock_frappe.utils.today.return_value = "2026-04-10"
		mock_frappe.utils.add_days.side_effect = lambda date_str, days: (
			getdate(date_str) + frappe.utils.timedelta(days=days)
		).strftime("%Y-%m-%d")


		result = get_project_dashboard_data("PROJ-001")

		self.assertEqual(result["project_name"], "Website Redesign")
		self.assertEqual(result["status"], "Open")
		self.assertEqual(result["expected_end_date"], "2026-04-15")
		self.assertIsNone(result["actual_end_date"])
		self.assertEqual(result["percent_complete"], 50.0)
		self.assertEqual(result["total_logged_hours"], 120.5)
		self.assertEqual(result["total_costing_amount"], 10000.0)
		self.assertEqual(result["total_purchase_cost"], 2000.0)
		self.assertEqual(result["actual_spend"], 12000.0) # total_costing + total_purchase
		self.assertEqual(result["budget_amount"], 0.0) # Placeholder
		self.assertEqual(result["resource_utilization_percent"], 0.0) # Placeholder

		# Check upcoming deadline logic
		self.assertEqual(len(result["upcoming_deadlines"]), 1)
		self.assertEqual(result["upcoming_deadlines"][0]["project_name"], "Website Redesign")
		self.assertEqual(result["upcoming_deadlines"][0]["expected_end_date"], "2026-04-15")

		# Check recent tasks
		self.assertEqual(len(result["recent_tasks"]), 2)
		self.assertEqual(result["recent_tasks"][0]["subject"], "Design mockups")
		self.assertEqual(result["recent_tasks"][1]["subject"], "Develop frontend")


	@patch("erpnext.projects.dashboard.project_dashboard.frappe")
	def test_get_project_dashboard_data_no_timesheets(self, mock_frappe):
		# Mock Project document
		mock_project_doc = MagicMock()
		mock_project_doc.name = "PROJ-002"
		mock_project_doc.project_name = "Marketing Campaign"
		mock_project_doc.status = "Open"
		mock_project_doc.expected_end_date = "2026-03-25"
		mock_project_doc.actual_end_date = None
		mock_project_doc.percent_complete = 10.0
		mock_project_doc.total_costing_amount = 500.0
		mock_project_doc.total_billable_amount = 0.0
		mock_project_doc.total_purchase_cost = 100.0
		mock_project_doc.gross_margin = -100.0
		mock_project_doc.per_gross_margin = 0.0
		mock_project_doc.recent_tasks = []

		mock_frappe.get_doc.return_value = mock_project_doc

		# Mock Timesheet Detail query to return no hours
		mock_timesheet_detail_qb = MagicMock()
		mock_timesheet_detail_qb.select.return_value.where.return_value.run.return_value = [
			{"total_hours": None} # Or empty list depending on how query behaves
		]
		mock_frappe.qb.DocType.return_value = MagicMock()
		mock_frappe.qb.from_.return_value = mock_timesheet_detail_qb

		# Mock Frappe utils for date handling
		mock_frappe.utils.today.return_value = "2026-03-20"
		mock_frappe.utils.add_days.side_effect = lambda date_str, days: (
			getdate(date_str) + frappe.utils.timedelta(days=days)
		).strftime("%Y-%m-%d")


		result = get_project_dashboard_data("PROJ-002")

		self.assertEqual(result["project_name"], "Marketing Campaign")
		self.assertEqual(result["status"], "Open")
		self.assertEqual(result["expected_end_date"], "2026-03-25")
		self.assertIsNone(result["actual_end_date"])
		self.assertEqual(result["percent_complete"], 10.0)
		self.assertEqual(result["total_logged_hours"], 0.0)
		self.assertEqual(result["total_costing_amount"], 500.0)
		self.assertEqual(result["total_purchase_cost"], 100.0)
		self.assertEqual(result["actual_spend"], 600.0)
		self.assertEqual(result["budget_amount"], 0.0)
		self.assertEqual(result["resource_utilization_percent"], 0.0)

		# Check upcoming deadline logic (deadline is within 7 days)
		self.assertEqual(len(result["upcoming_deadlines"]), 1)
		self.assertEqual(result["upcoming_deadlines"][0]["project_name"], "Marketing Campaign")

		# Check recent tasks
		self.assertEqual(len(result["recent_tasks"]), 0)


	@patch("erpnext.projects.dashboard.project_dashboard.frappe")
	def test_get_project_dashboard_data_past_deadline(self, mock_frappe):
		# Mock Project document with past deadline
		mock_project_doc = MagicMock()
		mock_project_doc.name = "PROJ-003"
		mock_project_doc.project_name = "Old Project"
		mock_project_doc.status = "Completed"
		mock_project_doc.expected_end_date = "2026-01-01"
		mock_project_doc.actual_end_date = "2026-01-05"
		mock_project_doc.percent_complete = 100.0
		mock_project_doc.total_costing_amount = 15000.0
		mock_project_doc.total_billable_amount = 12000.0
		mock_project_doc.total_purchase_cost = 3000.0
		mock_project_doc.gross_margin = 9000.0
		mock_project_doc.per_gross_margin = 75.0
		mock_project_doc.recent_tasks = []

		mock_frappe.get_doc.return_value = mock_project_doc

		# Mock Timesheet Detail query for total hours
		mock_timesheet_detail_qb = MagicMock()
		mock_timesheet_detail_qb.select.return_value.where.return_value.run.return_value = [
			{"total_hours": 200.0}
		]
		mock_frappe.qb.DocType.return_value = MagicMock()
		mock_frappe.qb.from_.return_value = mock_timesheet_detail_qb

		# Mock Frappe utils for date handling
		mock_frappe.utils.today.return_value = "2026-03-20"
		# Ensure today is after the expected end date
		mock_frappe.utils.add_days.side_effect = lambda date_str, days: (
			getdate(date_str) + frappe.utils.timedelta(days=days)
		).strftime("%Y-%m-%d")


		result = get_project_dashboard_data("PROJ-003")

		self.assertEqual(result["project_name"], "Old Project")
		self.assertEqual(result["status"], "Completed")
		self.assertEqual(result["expected_end_date"], "2026-01-01")
		self.assertEqual(result["actual_end_date"], "2026-01-05")
		self.assertEqual(result["percent_complete"], 100.0)
		self.assertEqual(result["total_logged_hours"], 200.0)
		self.assertEqual(result["actual_spend"], 18000.0)

		# Check upcoming deadline logic (deadline is in the past)
		self.assertEqual(len(result["upcoming_deadlines"]), 0)

		# Check recent tasks
		self.assertEqual(len(result["recent_tasks"]), 0)


	@patch("erpnext.projects.dashboard.project_dashboard.frappe")
	def test_get_project_dashboard_data_no_expected_end_date(self, mock_frappe):
		# Mock Project document with no expected end date
		mock_project_doc = MagicMock()
		mock_project_doc.name = "PROJ-004"
		mock_project_doc.project_name = "Ongoing Project"
		mock_project_doc.status = "Open"
		mock_project_doc.expected_end_date = None
		mock_project_doc.actual_end_date = None
		mock_project_doc.percent_complete = 30.0
		mock_project_doc.total_costing_amount = 7000.0
		mock_project_doc.total_billable_amount = 5000.0
		mock_project_doc.total_purchase_cost = 1500.0
		mock_project_doc.gross_margin = 3500.0
		mock_project_doc.per_gross_margin = 70.0
		mock_project_doc.recent_tasks = []

		mock_frappe.get_doc.return_value = mock_project_doc

		# Mock Timesheet Detail query for total hours
		mock_timesheet_detail_qb = MagicMock()
		mock_timesheet_detail_qb.select.return_value.where.return_value.run.return_value = [
			{"total_hours": 80.0}
		]
		mock_frappe.qb.DocType.return_value = MagicMock()
		mock_frappe.qb.from_.return_value = mock_timesheet_detail_qb

		# Mock Frappe utils for date handling
		mock_frappe.utils.today.return_value = "2026-03-20"


		result = get_project_dashboard_data("PROJ-004")

		self.assertEqual(result["project_name"], "Ongoing Project")
		self.assertEqual(result["status"], "Open")
		self.assertIsNone(result["expected_end_date"])
		self.assertIsNone(result["actual_end_date"])
		self.assertEqual(result["percent_complete"], 30.0)
		self.assertEqual(result["total_logged_hours"], 80.0)
		self.assertEqual(result["actual_spend"], 8500.0)

		# Check upcoming deadline logic (no expected end date)
		self.assertEqual(len(result["upcoming_deadlines"]), 0)

		# Check recent tasks
		self.assertEqual(len(result["recent_tasks"]), 0)


	@patch("erpnext.projects.dashboard.project_dashboard.frappe")
	def test_get_project_dashboard_data_no_project_found(self, mock_frappe):
		# Mock frappe.get_doc to raise an exception if project not found
		mock_frappe.get_doc.side_effect = frappe.DoesNotExistError

		# Expect a DoesNotExistError to be raised
		with self.assertRaises(frappe.DoesNotExistError):
			get_project_dashboard_data("NONEXISTENT-PROJ")

