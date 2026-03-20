# Copyright (c) 2026, Gemini AI and Contributors
# License: MIT License. See license.txt

import frappe

def register_onboarding_hooks():
	"""Registers hooks for triggering onboarding workflows."""
	frappe.model.utils.add_custom_event_handler(
		"after_insert", "Customer", "erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow"
	)
	frappe.model.utils.add_custom_event_handler(
		"on_submit", "Sales Order", "erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow"
	)
	# Add hook for Sales Order status change to 'Closed' if needed, but 'on_submit' might be sufficient if 'Closed' is a final submission state.
	# If 'Closed' is achievable manually after submit, a separate hook might be required.
