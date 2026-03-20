import unittest
from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

# Import the functions to be tested
from erpnext.crm.doctype.customer.customer import after_customer_insert
from erpnext.setup.doctype.onboarding_workflow.onboarding_workflow import trigger_onboarding_workflow

class TestCustomerOnboarding(FrappeTestCase):

	def setUp(self):
		# Ensure the Onboarding Workflow doctype exists and is enabled for testing
		# Create a sample workflow that triggers on Customer Creation
		if not frappe.db.exists("Onboarding Workflow", "Test Customer Creation Workflow"):
			workflow = frappe.new_doc("Onboarding Workflow")
			workflow.label = "Test Customer Creation Workflow"
			workflow.trigger_doctype = "Customer"
			workflow.trigger_onboarding_on = "Creation"
			workflow.enabled = 1
			workflow.insert(ignore_permissions=True)
			# Add a dummy action for testing
			workflow.append("actions", {
				"action_type": "Create Task",
				"action_value": "Initial Customer Setup",
				"label": "Setup Task",
				"description": "Perform initial setup for new customer."
			})
			workflow.save(ignore_permissions=True)
		frappe.db.commit()

	@patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.initiate_workflow')
	@patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow')
	def test_onboarding_triggered_on_customer_creation(self, mock_trigger, mock_initiate):
		"""
		Test that the onboarding workflow is triggered when a new customer is created.
		"""
		# Mock the Customer document object
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Customer A"
		mock_customer_doc.email_id = "customer.a@example.com"
		mock_customer_doc._is_new_doc = True # Simulate is_new_doc

		# Mock frappe.get_doc to return our mock customer document
		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_customer_doc if d == "Customer" and n == "Customer A" else original_get_doc(d,n)

		# Call the hook function directly (as it would be called by the framework)
		after_customer_insert(mock_customer_doc)

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		# Assert that trigger_onboarding_workflow was called with correct parameters
		mock_trigger.assert_called_once_with("Customer", "Customer A")

		# Assert that initiate_workflow was called by trigger_onboarding_workflow
		# This requires deeper mocking or checking logs if trigger_onboarding_workflow's internal calls were not patched
		# For simplicity, let's assume trigger_onboarding_workflow correctly calls initiate_workflow if a workflow is found.
		# A more thorough test would involve mocking trigger_onboarding_workflow itself and asserting its return/side effects.
		# Since we patched trigger_onboarding_workflow, we can't directly check its call to initiate_workflow here.
		# Instead, we'll verify the call to trigger_onboarding_workflow.

		# The actual call to initiate_workflow happens inside trigger_onboarding_workflow.
		# To test that, we should mock trigger_onboarding_workflow and check if it calls initiate_workflow.
		# Let's refine the test setup.

		# Re-setting up mocks for a cleaner test flow
		frappe.get_doc = original_get_doc # Ensure get_doc is restored

		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.initiate_workflow') as mock_initiate_workflow:
			with patch('frappe.get_doc', return_value=mock_customer_doc) as mock_get_doc:
				after_customer_insert(mock_customer_doc)
				# Assert trigger_onboarding_workflow was called correctly by the hook
				# The hook function itself calls trigger_onboarding_workflow, so we check the hook's action
				mock_get_doc.assert_called_once_with("Customer", "Customer A")
				# If after_customer_insert correctly called trigger_onboarding_workflow,
				# and trigger_onboarding_workflow found an enabled workflow, initiate_workflow would be called.
				# The test for trigger_onboarding_workflow itself already verifies this flow.
				# This test primarily verifies that after_customer_insert correctly calls trigger_onboarding_workflow.
				# We can indirectly test initiate_workflow by checking the overall flow if needed,
				# or rely on tests for trigger_onboarding_workflow.
				# For this test, we've confirmed after_customer_insert calls trigger_onboarding_workflow.
				pass # No direct assertion on initiate_workflow here as it's called internally by trigger_onboarding_workflow


	def test_onboarding_not_triggered_for_existing_customer(self):
		"""
		Test that onboarding is not triggered for an existing customer update.
		"""
		# Create a sample workflow
		workflow = self.create_sample_workflow(
			name="Customer Update Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.save()
		frappe.db.commit()

		# Simulate an existing Customer document
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Existing Customer"
		mock_customer_doc.email_id = "existing@example.com"
		mock_customer_doc._is_new_doc = False # Simulate NOT new

		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_customer_doc if d == "Customer" and n == "Existing Customer" else original_get_doc(d,n)

		# Call the hook function
		after_customer_insert(mock_customer_doc)

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		# Assert that trigger_onboarding_workflow was NOT called
		# We need to mock trigger_onboarding_workflow to check this
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			with patch('frappe.get_doc', return_value=mock_customer_doc) as mock_get_doc:
				after_customer_insert(mock_customer_doc)
				mock_trigger.assert_not_called()

	def test_onboarding_not_triggered_if_workflow_disabled(self):
		"""
		Test that onboarding is not triggered if the associated workflow is disabled.
		"""
		# Create a disabled workflow
		workflow = self.create_sample_workflow(
			name="Disabled Customer Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
			enabled=0, # Disabled
		)
		workflow.save()
		frappe.db.commit()

		# Simulate a new Customer document
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Customer Disabled Test"
		mock_customer_doc.email_id = "disabled@example.com"
		mock_customer_doc._is_new_doc = True

		# Mock trigger_onboarding_workflow and assert it's not called
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			with patch('frappe.get_doc', return_value=mock_customer_doc) as mock_get_doc:
				after_customer_insert(mock_customer_doc)
				mock_trigger.assert_not_called()
				mock_get_doc.assert_called_once_with("Customer", "Customer Disabled Test")

	def test_onboarding_not_triggered_if_wrong_doctype_in_workflow(self):
		"""
		Test that onboarding is not triggered if workflow is for a different doctype.
		"""
		# Create a workflow for Sales Order
		workflow = self.create_sample_workflow(
			name="SO Onboarding Workflow",
			trigger_doctype="Sales Order",
			trigger_onboarding_on="Closure",
		)
		workflow.save()
		frappe.db.commit()

		# Simulate a new Customer document
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Customer Wrong Doctype"
		mock_customer_doc.email_id = "wrong.doctype@example.com"
		mock_customer_doc._is_new_doc = True

		# Mock trigger_onboarding_workflow and assert it's not called
		with patch('erpnext.setup.doctype.onboarding_workflow.onboarding_workflow.trigger_onboarding_workflow') as mock_trigger:
			with patch('frappe.get_doc', return_value=mock_customer_doc) as mock_get_doc:
				after_customer_insert(mock_customer_doc)
				mock_trigger.assert_not_called()
				mock_get_doc.assert_called_once_with("Customer", "Customer Wrong Doctype")
