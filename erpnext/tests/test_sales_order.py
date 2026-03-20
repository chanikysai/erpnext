import unittest
from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

# Import the functions to be tested
from erpnext.sales.doctype.sales_order.sales_order import on_sales_order_submit
from erpnext.setup.doctype.onboarding_workflow.onboarding_workflow import trigger_onboarding_workflow

class TestSalesOrderOnboarding(FrappeTestCase):

	def setUp(self):
		# Ensure the Onboarding Workflow doctype exists and is enabled for testing
		# Create a sample workflow that triggers on Sales Order Closure
		if not frappe.db.exists("Onboarding Workflow", "Test SO Closure Workflow"):
			workflow = frappe.new_doc("Onboarding Workflow")
			workflow.label = "Test SO Closure Workflow"
			workflow.trigger_doctype = "Sales Order"
			workflow.trigger_onboarding_on = "Closure"
			workflow.enabled = 1
			workflow.insert(ignore_permissions=True)
			# Add a dummy action for testing
			workflow.append("actions", {
				"action_type": "Create Task",
				"action_value": "Post-sale follow-up",
				"label": "SO Follow-up Task",
				"description": "Follow up after sales order closure."
			})
			workflow.save(ignore_permissions=True)
		frappe.db.commit()

	@patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.initiate_workflow')
	@patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow')
	def test_onboarding_triggered_on_so_closure(self, mock_trigger, mock_initiate):
		"""
		Test that the onboarding workflow is triggered when a Sales Order status is 'Closed'.
		"""
		# Mock a Sales Order document with status 'Closed'
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-TEST-001"
		mock_so_doc.status = "Closed"
		mock_so_doc.customer = "Test Customer SO"
		mock_so_doc.email_id = "so.customer@example.com" # This is mock, actual customer email needed for full test

		# Mock frappe.get_doc to return our mock SO document
		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_so_doc if d == "Sales Order" and n == "SO-TEST-001" else original_get_doc(d,n)

		# Call the hook function (on_sales_order_submit)
		on_sales_order_submit(mock_so_doc)

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		# Assert that trigger_onboarding_workflow was called with correct parameters
		mock_trigger.assert_called_once_with("Sales Order", "SO-TEST-001")

		# The actual call to initiate_workflow happens inside trigger_onboarding_workflow.
		# We rely on trigger_onboarding_workflow's tests to ensure it correctly calls initiate_workflow.
		# This test verifies that on_sales_order_submit correctly calls trigger_onboarding_workflow.

	def test_onboarding_not_triggered_if_so_not_closed(self):
		"""
		Test that onboarding is not triggered if Sales Order status is not 'Closed'.
		"""
		# Mock a Sales Order document with status 'Completed' (not 'Closed')
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-TEST-002"
		mock_so_doc.status = "Completed" # Not Closed
		mock_so_doc.customer = "Test Customer SO 2"
		mock_so_doc.email_id = "so.customer2@example.com"

		# Mock frappe.get_doc
		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_so_doc if d == "Sales Order" and n == "SO-TEST-002" else original_get_doc(d,n)

		# Mock trigger_onboarding_workflow and assert it's not called
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			on_sales_order_submit(mock_so_doc)
			mock_trigger.assert_not_called()

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

	def test_onboarding_not_triggered_if_workflow_disabled_for_so(self):
		"""
		Test that onboarding is not triggered if the associated workflow is disabled.
		"""
		# Create a disabled workflow for Sales Order
		workflow = self.create_sample_workflow(
			name="Disabled SO Workflow",
			trigger_doctype="Sales Order",
			trigger_onboarding_on="Closure",
			enabled=0, # Disabled
		)
		workflow.save()
		frappe.db.commit()

		# Mock a closed Sales Order
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-TEST-DISABLED"
		mock_so_doc.status = "Closed"
		mock_so_doc.customer = "Test Customer SO Disabled"
		mock_so_doc.email_id = "so.disabled@example.com"

		# Mock frappe.get_doc and trigger_onboarding_workflow
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			with patch('frappe.get_doc', return_value=mock_so_doc) as mock_get_doc:
				on_sales_order_submit(mock_so_doc)
				mock_trigger.assert_not_called()
				mock_get_doc.assert_called_once_with("Sales Order", "SO-TEST-DISABLED")

	def test_onboarding_not_triggered_if_workflow_for_wrong_doctype(self):
		"""
		Test that onboarding is not triggered if workflow is for a different doctype.
		"""
		# Create a workflow for Customer, not Sales Order
		workflow = self.create_sample_workflow(
			name="Customer Workflow for SO Test",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.save()
		frappe.db.commit()

		# Mock a closed Sales Order
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-TEST-WRONG-DOCTYPE"
		mock_so_doc.status = "Closed"
		mock_so_doc.customer = "Test Customer SO Wrong Doctype"
		mock_so_doc.email_id = "so.wrong.doctype@example.com"

		# Mock frappe.get_doc and trigger_onboarding_workflow
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			with patch('frappe.get_doc', return_value=mock_so_doc) as mock_get_doc:
				on_sales_order_submit(mock_so_doc)
				mock_trigger.assert_not_called()
				mock_get_doc.assert_called_once_with("Sales Order", "SO-TEST-WRONG-DOCTYPE")

	def test_trigger_onboarding_workflow_handles_sales_order_closure(self):
		"""
		Test that trigger_onboarding_workflow correctly identifies SO closure for triggering.
		"""
		# Create a workflow for Sales Order Closure
		workflow = self.create_sample_workflow(
			name="SO Closure Trigger Test",
			trigger_doctype="Sales Order",
			trigger_onboarding_on="Closure",
		)
		workflow.save()
		frappe.db.commit()

		# Mock a closed Sales Order
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-CLOSURE-TEST"
		mock_so_doc.status = "Closed"

		# Mock initiate_workflow and assert it's called
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.initiate_workflow') as mock_initiate:
			with patch('frappe.get_doc', return_value=mock_so_doc) as mock_get_doc:
				trigger_onboarding_workflow("Sales Order", "SO-CLOSURE-TEST")
				mock_get_doc.assert_called_once_with("Sales Order", "SO-CLOSURE-TEST")
				mock_initiate.assert_called_once()

	def test_trigger_onboarding_workflow_does_not_trigger_on_so_submit_if_not_closed(self):
		"""
		Test that trigger_onboarding_workflow does not trigger if SO is submitted but not closed.
		"""
		# Create a workflow for Sales Order Closure
		workflow = self.create_sample_workflow(
			name="SO Not Closed Trigger Test",
			trigger_doctype="Sales Order",
			trigger_onboarding_on="Closure",
		)
		workflow.save()
		frappe.db.commit()

		# Mock a submitted (but not closed) Sales Order
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-NOT-CLOSED-TEST"
		mock_so_doc.status = "To Deliver and Bill" # Example status, not Closed

		# Mock initiate_workflow and assert it's NOT called
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.initiate_workflow') as mock_initiate:
			with patch('frappe.get_doc', return_value=mock_so_doc) as mock_get_doc:
				trigger_onboarding_workflow("Sales Order", "SO-NOT-CLOSED-TEST")
				mock_get_doc.assert_called_once_with("Sales Order", "SO-NOT-CLOSED-TEST")
				mock_initiate.assert_not_called()
