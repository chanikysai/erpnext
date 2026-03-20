# Copyright (c) 2026, Gemini AI and Contributors
# License: MIT License. See license.txt

from erpnext.setup.doctype.onboarding_workflow.onboarding_workflow import trigger_onboarding_workflow

# --- Customer Doctype Modifications ---
# Hook for after_insert event for Customer
# This will trigger the onboarding workflow when a new customer is created.
# customer.after_insert calls update_lead_status, which doesn't directly trigger onboarding.
# We need to hook directly into the Customer doctype's after_insert event.
def after_customer_insert(doc):
	if doc.is_new():
		trigger_onboarding_workflow("Customer", doc.name)

# --- Sales Order Doctype Modifications ---
# Hook for on_submit event for Sales Order
# This will trigger the onboarding workflow when a Sales Order is submitted and possibly closed.
def on_sales_order_submit(doc):
	# The trigger_onboarding_workflow function checks for 'Closed' status for Sales Orders.
	# If 'Closed' is a state achieved after submission (or a final state), this hook will work.
	# If 'Closed' can be set manually or via a different mechanism after submit,
	# a more specific hook might be needed. For now, assuming submit might lead to closure or is the relevant event.
	trigger_onboarding_workflow("Sales Order", doc.name)

# --- Manual Hook Registration (if hooks.py is not automatically processed) ---
# In a typical ERPNext setup, hooks.py is automatically read.
# If not, manual registration might be needed in site_config.json or similar.
# For this context, we assume hooks.py is the correct place.
