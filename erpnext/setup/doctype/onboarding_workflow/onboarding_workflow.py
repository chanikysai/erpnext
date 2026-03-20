# Copyright (c) 2026, Gemini AI and Contributors
# License: MIT License. See license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today

# Import ToDo doctype for task creation
from erpnext.hr.doctype.todo.todo import ToDo


class OnboardingWorkflow(Document):
	pass


def trigger_onboarding_workflow(doctype: str, docname: str):
	"""
	Triggers the onboarding workflow based on the document type and name.
	This function will be called from Customer and Sales Order doctypes.
	"""
	doc = frappe.get_doc(doctype, docname)
	if not doc:
		frappe.log_error(f"Could not fetch document {docname} of type {doctype}")
		return

	workflow_docs = frappe.get_all(
		"Onboarding Workflow",
		filters={"enabled": 1, "linked_to_doctype": doctype},
		fields=["name", "trigger_onboarding_on", "actions", "label"],
	)

	for workflow_doc in workflow_docs:
		trigger_condition_met = False
		if workflow_doc.trigger_onboarding_on == "Creation" and doc.is_new_doc:
			trigger_condition_met = True
		elif (
			workflow_doc.trigger_onboarding_on == "Closure"
			and doctype == "Sales Order"
			and doc.status == "Closed" # Assuming 'Closed' status signifies closure
		):
			trigger_condition_met = True

		if trigger_condition_met:
			frappe.msgprint(
				f"Initiating onboarding for {doctype} {docname} via '{workflow_doc.trigger_onboarding_on}' trigger in workflow '{workflow_doc.label}' ({workflow_doc.name})"
			)
			initiate_workflow(workflow_doc, doctype, docname)


def initiate_workflow(workflow_doc: Document, trigger_doctype: str, trigger_docname: str):
	"""
	Initiates the onboarding workflow by executing defined actions.
	"""
	if not workflow_doc.actions:
		frappe.msgprint(f"No actions defined for workflow '{workflow_doc.label}'.")
		return

	recipient_email = None
	if trigger_doctype == "Customer":
		recipient_email = frappe.db.get_value("Customer", trigger_docname, "email_id")
	elif trigger_doctype == "Sales Order":
		# Try to get customer email from Sales Order
		customer_name = frappe.db.get_value("Sales Order", trigger_docname, "customer")
		if customer_name:
			recipient_email = frappe.db.get_value("Customer", customer_name, "email_id")

	if not recipient_email:
		frappe.log_error(f"Could not determine recipient email for {trigger_doctype} {trigger_docname}. Skipping email actions.")

	for action in workflow_doc.actions:
		action_type = action.action_type
		action_value = action.action_value
		action_label = action.label or action_type

		try:
			if action_type == "Send Email":
				if recipient_email:
					email_subject = f"Onboarding: {action_label} for {trigger_doctype} {trigger_docname}"
					frappe.sendmail(
						recipients=[recipient_email],
						subject=email_subject,
						message=f"Regarding your onboarding: {action.description}. Details: {action_value}",
						# Consider using templates for more complex emails
					)
					frappe.msgprint(f"Sent email action '{action_label}' to {recipient_email}.")
				else:
					frappe.msgprint(f"Skipping email action '{action_label}': No recipient email found.")

			elif action_type == "Create Task":
				# Create a ToDo item
				todo = frappe.new_doc("ToDo")
				todo.description = f"{action_label}: {action.description} (Linked to: {trigger_doctype} {trigger_docname})"
				todo.owner = frappe.session.user # Assign to current user, or make assignable
				todo.status = "Open"
				todo.reference_doctype = trigger_doctype
				todo.reference_name = trigger_docname
				todo.save(ignore_permissions=True)
				frappe.msgprint(f"Created task '{action_label}'.")

			elif action_type == "Provide Training Access":
				# This is informational for now. Could be used to generate a link or notification.
				frappe.msgprint(
					f"Provide training access action '{action_label}': {action.description}. Access details: {action_value}"
				)
			else:
				frappe.msgprint(f"Unknown action type '{action_type}' for action '{action_label}'.")

		except Exception as e:
			frappe.log_error(f"Error executing action '{action_label}' ({action_type}): {e}", title="Onboarding Workflow Error")
			frappe.msgprint(f"Failed to execute action '{action_label}'. See logs for details.")

