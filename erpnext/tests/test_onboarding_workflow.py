import unittest
from frappe.tests.utils import FrappeTestCase
from frappe import db

# Assuming the Onboarding Workflow doctype is accessible and can be created
from erpnext.setup.doctype.onboarding_workflow.onboarding_workflow import (
	trigger_onboarding_workflow,
	initiate_workflow,
)

class TestOnboardingWorkflow(FrappeTestCase):
	def setUp(self):
		# Clear existing workflows to ensure a clean state for tests
		db.delete("Onboarding Workflow")
		db.delete("Onboarding Workflow Action")
		frappe.db.commit()

	def tearDown(self):
		# Clean up created workflows after each test
		db.delete("Onboarding Workflow")
		db.delete("Onboarding Workflow Action")
		frappe.db.commit()

	def create_sample_workflow(self, name="Sample Workflow", trigger_doctype="Customer", trigger_onboarding_on="Creation", enabled=1):
		"""Helper to create a sample Onboarding Workflow document."""
		workflow = frappe.new_doc("Onboarding Workflow")
		workflow.label = name
		workflow.trigger_doctype = trigger_doctype
		workflow.trigger_onboarding_on = trigger_onboarding_on
		workflow.enabled = enabled
		workflow.insert(ignore_permissions=True)
		return workflow

	def test_workflow_creation_trigger(self):
		"""Test that workflow triggers on customer creation."""
		# Create a sample workflow that triggers on Customer Creation
		workflow = self.create_sample_workflow(
			name="Customer Creation Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.save()

		# Mock frappe.msgprint and initiate_workflow to check if they are called
		# We will directly check if initiate_workflow is called in a more integrated test
		# For now, we check if trigger_onboarding_workflow finds the workflow
		frappe.db.commit()

		# Simulate a new Customer document creation
		# This requires mocking frappe.get_doc and checking is_new_doc attribute
		# For simplicity, we will directly call trigger_onboarding_workflow for now
		# In a real scenario, this would be triggered by a Customer.after_insert hook

		# Mocking frappe.get_doc to simulate a new customer doc
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Test Customer"
		mock_customer_doc.email_id = "test@example.com"
		mock_customer_doc._is_new_doc = True # Simulate is_new_doc for the test

		# Temporarily patch frappe.get_doc to return our mock doc
		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_customer_doc if d == "Customer" and n == "Test Customer" else original_get_doc(d,n)

		# Call the trigger function
		trigger_onboarding_workflow("Customer", "Test Customer")

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		# Assert that initiate_workflow was called (we'll verify output in a later step or more complex test)
		# For now, let's check if any msgprint indicates a workflow was found and intended to be initiated
		# In a real test, you'd assert against mock calls.
		# This basic check verifies the workflow was found and the condition was met.
		self.assertTrue(frappe.get_last_message().startswith("Initiating onboarding for Customer Test Customer"))


	def test_workflow_closure_trigger_sales_order(self):
		"""Test that workflow triggers on Sales Order closure."""
		# Create a sample workflow that triggers on Sales Order Closure
		workflow = self.create_sample_workflow(
			name="SO Closure Workflow",
			trigger_doctype="Sales Order",
			trigger_onboarding_on="Closure",
		)
		workflow.save()
		frappe.db.commit()

		# Simulate a Sales Order document that is 'Closed'
		# Mocking frappe.get_doc to simulate a closed Sales Order doc
		mock_so_doc = frappe.new_doc("Sales Order")
		mock_so_doc.name = "SO-00001"
		mock_so_doc.status = "Closed"
		mock_so_doc._is_new_doc = False # Not new

		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_so_doc if d == "Sales Order" and n == "SO-00001" else original_get_doc(d,n)

		# Call the trigger function
		trigger_onboarding_workflow("Sales Order", "SO-00001")

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		self.assertTrue(frappe.get_last_message().startswith("Initiating onboarding for Sales Order SO-00001"))

	def test_workflow_no_trigger_if_disabled(self):
		"""Test that disabled workflow does not trigger."""
		# Create a disabled workflow
		workflow = self.create_sample_workflow(
			name="Disabled Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
			enabled=0,
		)
		workflow.save()
		frappe.db.commit()

		# Simulate a new Customer document creation
		mock_customer_doc = frappe.new_doc("Customer")
		mock_customer_doc.name = "Test Customer Disabled"
		mock_customer_doc.email_id = "test.disabled@example.com"
		mock_customer_doc._is_new_doc = True

		original_get_doc = frappe.get_doc
		frappe.get_doc = lambda d, n: mock_customer_doc if d == "Customer" and n == "Test Customer" else original_get_doc(d,n)

		# Call the trigger function - it should not find enabled workflows
		trigger_onboarding_workflow("Customer", "Test Customer Disabled")

		# Restore original frappe.get_doc
		frappe.get_doc = original_get_doc

		# Assert that no onboarding initiation message was printed
		# Check if the last message is NOT related to initiating onboarding
		self.assertFalse(frappe.get_last_message().startswith("Initiating onboarding"))

	def test_initiate_workflow_sends_email(self):
		"""Test that initiate_workflow correctly sends an email action."""
		workflow = self.create_sample_workflow(
			name="Email Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.append("actions", {
			"action_type": "Send Email",
			"action_value": "Onboarding Welcome Email", # Assuming this is an email template name or subject
			"label": "Welcome Email",
			"description": "Send a welcome email to the new customer."
		})
		workflow.save()
		frappe.db.commit()

		# Mock frappe.sendmail to check if it's called
		original_sendmail = frappe.sendmail
		frappe.sendmail = unittest.mock.MagicMock()

		# Simulate initiating workflow for a customer with an email
		trigger_doctype = "Customer"
		trigger_docname = "Cust123"
		customer_email = "customer@example.com"

		# Mock frappe.db.get_value to return the email
		original_db_get_value = frappe.db.get_value
		frappe.db.get_value = lambda d, n, f: customer_email if d == "Customer" and n == trigger_docname and f == "email_id" else original_db_get_value(d, n, f)

		initiate_workflow(workflow, trigger_doctype, trigger_docname)

		# Restore original functions
		frappe.sendmail = original_sendmail
		frappe.db.get_value = original_db_get_value

		# Assert that sendmail was called correctly
		frappe.sendmail.assert_called_once()
		call_args, call_kwargs = frappe.sendmail.call_args
		self.assertEqual(call_kwargs["recipients"], [customer_email])
		self.assertIn("Onboarding: Welcome Email for Customer Cust123", call_kwargs["subject"])
		self.assertIn("Regarding your onboarding: Send a welcome email to the new customer.", call_kwargs["message"])

	def test_initiate_workflow_creates_task(self):
		"""Test that initiate_workflow correctly creates a task."""
		workflow = self.create_sample_workflow(
			name="Task Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.append("actions", {
			"action_type": "Create Task",
			"action_value": "Follow up on onboarding",
			"label": "Follow Up Task",
			"description": "Schedule a follow-up call."
		})
		workflow.save()
		frappe.db.commit()

		# Mock frappe.new_doc and save for ToDo
		original_new_doc = frappe.new_doc
		mock_todo_doc = unittest.mock.MagicMock()
		mock_todo_doc.description = ""
		mock_todo_doc.owner = frappe.session.user
		mock_todo_doc.status = "Open"
		mock_todo_doc.reference_doctype = None
		mock_todo_doc.reference_name = None
		mock_todo_doc.save = unittest.mock.MagicMock()
		frappe.new_doc = lambda d: mock_todo_doc if d == "ToDo" else original_new_doc(d)

		trigger_doctype = "Customer"
		trigger_docname = "Cust456"

		initiate_workflow(workflow, trigger_doctype, trigger_docname)

		# Restore original functions
		frappe.new_doc = original_new_doc

		# Assert that ToDo was created and saved correctly
		mock_todo_doc.save.assert_called_once()
		self.assertEqual(mock_todo_doc.description, "Follow Up Task: Schedule a follow-up call. (Linked to: Customer Cust456)")
		self.assertEqual(mock_todo_doc.owner, frappe.session.user)
		self.assertEqual(mock_todo_doc.status, "Open")
		self.assertEqual(mock_todo_doc.reference_doctype, trigger_doctype)
		self.assertEqual(mock_todo_doc.reference_name, trigger_docname)

	def test_initiate_workflow_provides_training_access(self):
		"""Test that initiate_workflow handles 'Provide Training Access' action."""
		workflow = self.create_sample_workflow(
			name="Training Workflow",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.append("actions", {
			"action_type": "Provide Training Access",
			"action_value": "https://example.com/training",
			"label": "Training Link",
			"description": "Access training portal."
		})
		workflow.save()
		frappe.db.commit()

		# Mock frappe.msgprint to check its calls
		original_msgprint = frappe.msgprint
		frappe.msgprint = unittest.mock.MagicMock()

		trigger_doctype = "Customer"
		trigger_docname = "Cust789"

		initiate_workflow(workflow, trigger_doctype, trigger_docname)

		# Restore original function
		frappe.msgprint = original_msgprint

		# Assert that msgprint was called for the training access action
		frappe.msgprint.assert_any_call(
			"Provide training access action 'Training Link': Access training portal. Access details: https://example.com/training"
		)

	def test_initiate_workflow_handles_missing_recipient_email(self):
		"""Test that email action is skipped if recipient email is missing."""
		workflow = self.create_sample_workflow(
			name="Email Workflow No Email",
			trigger_doctype="Customer",
			trigger_onboarding_on="Creation",
		)
		workflow.append("actions", {
			"action_type": "Send Email",
			"action_value": "Onboarding Welcome Email",
			"label": "Welcome Email",
			"description": "Send a welcome email to the new customer."
		})
		workflow.save()
		frappe.db.commit()

		# Mock frappe.sendmail and frappe.msgprint
		original_sendmail = frappe.sendmail
		original_msgprint = frappe.msgprint
		frappe.sendmail = unittest.mock.MagicMock()
		frappe.msgprint = unittest.mock.MagicMock()

		# Simulate initiating workflow for a customer with no email
		trigger_doctype = "Customer"
		trigger_docname = "CustNoEmail"

		# Mock frappe.db.get_value to return None for email_id
		original_db_get_value = frappe.db.get_value
		frappe.db.get_value = lambda d, n, f: None if d == "Customer" and n == trigger_docname and f == "email_id" else original_db_get_value(d, n, f)

		initiate_workflow(workflow, trigger_doctype, trigger_docname)

		# Restore original functions
		frappe.sendmail = original_sendmail
		frappe.msgprint = original_msgprint
		frappe.db.get_value = original_db_get_value

		# Assert that sendmail was NOT called
		frappe.sendmail.assert_not_called()
		# Assert that msgprint indicated skipping the email action
		frappe.msgprint.assert_any_call("Skipping email action 'Welcome Email': No recipient email found.")
