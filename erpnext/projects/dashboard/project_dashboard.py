# Copyright (c) 2026, Gemini AI and Contributors
# License: MIT License. See license.txt

import frappe
from frappe import _
from frappe.utils import flt, getdate, add_days
from frappe.query_builder.functions import Sum, Count


def get_project_dashboard_data(project_name: str):
	"""
	Fetches aggregated data for a single project to populate the dashboard.
	Calculates:
	- Project status
	- Upcoming deadlines
	- Total logged hours from timesheets
	- Basic budget vs. actual spend (using project's costing amounts)
	"""
	project_data = frappe.get_doc("Project", project_name)

	# Metrics for Project Dashboard
	dashboard_metrics = {
		"project_name": project_data.project_name,
		"status": project_data.status,
		"expected_end_date": getdate(project_data.expected_end_date).strftime("%Y-%m-%d") if project_data.expected_end_date else None,
		"actual_end_date": getdate(project_data.actual_end_date).strftime("%Y-%m-%d") if project_data.actual_end_date else None,
		"percent_complete": project_data.percent_complete,
		"total_logged_hours": 0.0,
		"total_costing_amount": flt(project_data.total_costing_amount),
		"total_billable_amount": flt(project_data.total_billable_amount),
		"total_purchase_cost": flt(project_data.total_purchase_cost),
		"gross_margin": flt(project_data.gross_margin),
		"per_gross_margin": flt(project_data.per_gross_margin),
	}

	# Fetch Timesheet data for total logged hours
	TimesheetDetail = frappe.qb.DocType("Timesheet Detail")
	timesheet_hours_query = (
		frappe.qb.from_(TimesheetDetail)
		.select(Sum(TimesheetDetail.hours).as_("total_hours"))
		.where((TimesheetDetail.project == project_name) & (TimesheetDetail.docstatus == 1))
	)
	timesheet_hours_result = timesheet_hours_query.run(as_dict=True)
	if timesheet_hours_result and timesheet_hours_result[0].total_hours:
		dashboard_metrics["total_logged_hours"] = flt(timesheet_hours_result[0].total_hours)

	# Placeholder for Resource Utilization %
	# This would typically involve comparing logged hours against estimated hours or capacity.
	# For now, we'll use total logged hours as a base.
	dashboard_metrics["resource_utilization_percent"] = 0.0 # Placeholder

	# Placeholder for Budget vs. Actual Spend (more detailed expense tracking needed)
	# Using project's costing amounts as a proxy for now.
	dashboard_metrics["actual_spend"] = dashboard_metrics["total_costing_amount"] + dashboard_metrics["total_purchase_cost"]
	dashboard_metrics["budget_amount"] = 0.0 # Placeholder: Requires budget data source


	# Determine upcoming deadlines (e.g., within next 7 days)
	upcoming_deadlines = []
	if project_data.expected_end_date:
		project_end_date = getdate(project_data.expected_end_date)
		today = getdate(frappe.utils.today())
		seven_days_from_now = add_days(today, 7)

		if today <= project_end_date <= seven_days_from_now:
			upcoming_deadlines.append({
				"name": project_data.name,
				"expected_end_date": project_data.expected_end_date,
				"project_name": project_data.project_name
			})
	dashboard_metrics["upcoming_deadlines"] = upcoming_deadlines

	# Fetch list of recent tasks for drill-down context (optional)
	Task = frappe.qb.DocType("Task")
	recent_tasks = (
		frappe.qb.from_(Task)
		.select(Task.name, Task.subject, Task.status, Task.progress, Task.exp_end_date)
		.where((Task.project == project_name) & (Task.docstatus < 2))
		.orderby(Task.exp_end_date.asc())
		.limit(5)
	).run(as_dict=True)
	dashboard_metrics["recent_tasks"] = recent_tasks


	return dashboard_metrics

