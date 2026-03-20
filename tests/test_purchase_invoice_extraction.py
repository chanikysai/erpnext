import unittest
from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

# Assume PurchaseInvoice class is available in the test environment
# from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import PurchaseInvoice # This might be complex to instantiate directly in tests

# Mock the PurchaseInvoice class and its methods for testing
class MockPurchaseInvoice(MagicMock):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.name = "TEST_PI_1" # Default name for mock
		self.supplier = "Test Supplier" # Default supplier
		self.invoice_date = None
		self.extracted_total_amount = None
		self.save = MagicMock()
		self.is_new = MagicMock(return_value=False) # Assume not a new document for testing

		# Mock default attributes if needed
		self.docstatus = 0
		self.doctype = "Purchase Invoice"


class TestPurchaseInvoiceExtraction(FrappeTestCase):

	def setUp(self):
		# Mocking frappe functions and methods used in the extraction logic
		frappe.get_all = MagicMock()
		frappe.get_doc = MagicMock()
		frappe.throw = MagicMock()
		frappe.msgprint = MagicMock()
		frappe.log_error = MagicMock()
		frappe.db = MagicMock() # Mock db operations if needed by the extraction logic directly
		frappe.utils = MagicMock()
		frappe.utils.getdate = lambda x: x # Simple passthrough for date mocking

		# Mock the external parser function
		self.mock_process_invoice_file = MagicMock()
		self.parser_module_patcher = patch("erpnext.accounts.ai.invoice_parser.process_invoice_file", self.mock_process_invoice_file)
		self.mock_process_invoice_file = self.parser_module_patcher.start()

		# Instantiate a mock PurchaseInvoice document
		self.mock_pi = MockPurchaseInvoice()

	def tearDown(self):
		self.parser_module_patcher.stop() # Stop patching after each test

	# --- Test for extract_invoice_details_from_attachment ---

	def test_extraction_success(self):
		# Mock attachments found
		mock_attachment_name = "test-file-1"
		mock_attachment_url = "/files/test-invoice.pdf"
		frappe.get_all.return_value = [{"name": mock_attachment_name, "file_name": "test-invoice.pdf", "file_url": mock_attachment_url}]

		# Mock the File document
		mock_file_doc = MagicMock()
		mock_file_doc.file_name = "test-invoice.pdf"
		mock_file_doc.file_url = mock_attachment_url
		frappe.get_doc.return_value = mock_file_doc

		# Mock the output of the parser
		parsed_data = {"vendor_name": "Mocked Vendor", "invoice_date": "2026-03-20", "total_amount": 150.75}
		self.mock_process_invoice_file.return_value = parsed_data

		# Call the method to test
		self.mock_pi.extract_invoice_details_from_attachment()

		# Assertions
		frappe.get_all.assert_called_once_with(
			"File",
			filters={"attached_to_name": self.mock_pi.name, "attached_to_doctype": self.mock_pi.doctype},
			fields=["name", "file_name", "file_url"],
			limit=1,
			order_by="creation DESC"
		)
		frappe.get_doc.assert_called_once_with("File", mock_attachment_name)
		self.mock_process_invoice_file.assert_called_once_with(mock_file_doc)

		# Check if fields were updated
		self.assertEqual(self.mock_pi.invoice_date, "2026-03-20")
		self.assertEqual(self.mock_pi.extracted_total_amount, 150.75)
		self.mock_pi.save.assert_called_once()
		frappe.msgprint.assert_called_once_with("Invoice details extracted successfully.")

	def test_no_attachments_found(self):
		# Mock no attachments found
		frappe.get_all.return_value = []
		self.mock_pi.supplier = "Test Supplier" # Ensure supplier is set

		# Call the method to test
		self.mock_pi.extract_invoice_details_from_attachment()

		# Assertions
		frappe.get_all.assert_called_once()
		frappe.throw.assert_called_once_with("No attachments found for this Purchase Invoice. Please attach an invoice file.")
		self.mock_pi.save.assert_not_called()
		self.mock_process_invoice_file.assert_not_called()

	def test_missing_supplier(self):
		self.mock_pi.supplier = None # Simulate missing supplier

		# Call the method to test
		self.mock_pi.extract_invoice_details_from_attachment()

		# Assertions
		frappe.throw.assert_called_once_with("Please select a Supplier before extracting invoice details.")
		frappe.get_all.assert_not_called()
		self.mock_pi.save.assert_not_called()
		self.mock_process_invoice_file.assert_not_called()

	def test_parser_returns_empty_data(self):
		# Mock attachments found
		mock_attachment_name = "test-file-1"
		mock_attachment_url = "/files/test-invoice.pdf"
		frappe.get_all.return_value = [{"name": mock_attachment_name, "file_name": "test-invoice.pdf", "file_url": mock_attachment_url}]
		mock_file_doc = MagicMock()
		frappe.get_doc.return_value = mock_file_doc

		# Mock parser to return empty data
		self.mock_process_invoice_file.return_value = {}
		self.mock_pi.supplier = "Test Supplier"

		# Call the method to test
		self.mock_pi.extract_invoice_details_from_attachment()

		# Assertions
		frappe.get_all.assert_called_once()
		frappe.get_doc.assert_called_once()
		self.mock_process_invoice_file.assert_called_once_with(mock_file_doc)
		frappe.msgprint.assert_called_once_with("No invoice data could be extracted from the attachment.")
		self.mock_pi.save.assert_not_called() # Save should not be called if no data is extracted

	def test_parser_raises_exception(self):
		# Mock attachments found
		mock_attachment_name = "test-file-1"
		mock_attachment_url = "/files/test-invoice.pdf"
		frappe.get_all.return_value = [{"name": mock_attachment_name, "file_name": "test-invoice.pdf", "file_url": mock_attachment_url}]
		mock_file_doc = MagicMock()
		frappe.get_doc.return_value = mock_file_doc

		# Mock parser to raise an exception
		self.mock_process_invoice_file.side_effect = Exception("Parsing failed")
		self.mock_pi.supplier = "Test Supplier"

		# Call the method to test
		with self.assertRaisesRegex(frappe.ValidationError, "An error occurred during invoice detail extraction"):
			self.mock_pi.extract_invoice_details_from_attachment()

		# Assertions
		frappe.get_all.assert_called_once()
		frappe.get_doc.assert_called_once()
		self.mock_process_invoice_file.assert_called_once_with(mock_file_doc)
		frappe.log_error.assert_called_once() # Ensure the exception was logged
		self.mock_pi.save.assert_not_called() # Save should not be called if an exception occurs

if __name__ == "__main__":
	unittest.main()
