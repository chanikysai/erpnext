import unittest
from unittest.mock import patch, MagicMock

import frappe
import pytesseract
from PIL import Image
import io
import re
import spacy

# Assuming invoice_parser.py is in a place accessible by the test environment
# If not, you might need to adjust sys.path or use relative imports carefully
from erpnext.accounts.ai.invoice_parser import (
	extract_text_from_pdf,
	extract_invoice_data,
	process_invoice_file,
)

# Mocking essential dependencies that might not be available in the test environment
# For actual testing, these would be replaced with stubs or mocks
try:
	nlp = spacy.load("en_core_web_sm")
except OSError:
	nlp = MagicMock() # Mock spaCy if not available

class TestInvoiceParser(unittest.TestCase):

	def setUp(self):
		# Mocking frappe functions that might be called
		frappe.log_error = MagicMock()
		frappe.log_info = MagicMock()
		frappe.throw = MagicMock()
		frappe.msgprint = MagicMock()
		frappe.get_path = MagicMock(return_value="/tmp/test_invoice.pdf") # Mock path
		frappe.get_doc = MagicMock() # Mock File document retrieval
		frappe.get_cached_value = MagicMock()
		frappe.db = MagicMock()
		frappe.utils = MagicMock()
		frappe.utils.getdate = lambda x: x # Simple passthrough for date mocking if needed

		# Mocking PIL Image for image processing
		self.mock_image = MagicMock(spec=Image.Image)

	# --- Test for extract_text_from_pdf ---
	@patch("erpnext.accounts.ai.invoice_parser.convert_from_path")
	@patch("pytesseract.image_to_string")
	def test_extract_text_from_pdf_success(self, mock_image_to_string, mock_convert_from_path):
		# Mock PDF conversion to return image objects
		mock_img1 = MagicMock(spec=Image.Image)
		mock_img2 = MagicMock(spec=Image.Image)
		mock_convert_from_path.return_value = [mock_img1, mock_img2]

		# Mock OCR output for each image
		mock_image_to_string.side_effect = ["Text from page 1.", "Text from page 2."]

		pdf_path = "/fake/path/to/invoice.pdf"
		extracted_text = extract_text_from_pdf(pdf_path)

		mock_convert_from_path.assert_called_once_with(pdf_path)
		self.assertEqual(mock_image_to_string.call_count, 2)
		self.assertIn("--- Page 1 ---", extracted_text)
		self.assertIn("Text from page 1.", extracted_text)
		self.assertIn("--- Page 2 ---", extracted_text)
		self.assertIn("Text from page 2.", extracted_text)
		self.assertIn("Text from page 1.
---
Text from page 2.", extracted_text)

	@patch("erpnext.accounts.ai.invoice_parser.convert_from_path", side_effect=ImportError("pdf2image not installed"))
	def test_extract_text_from_pdf_import_error(self, mock_convert_from_path):
		pdf_path = "/fake/path/to/invoice.pdf"
		with self.assertRaisesRegex(frappe.ValidationError, "PDF processing library not found"):
			extract_text_from_pdf(pdf_path)
		frappe.log_error.assert_called_once()

	@patch("erpnext.accounts.ai.invoice_parser.convert_from_path")
	@patch("pytesseract.image_to_string", side_effect=Exception("OCR Error"))
	def test_extract_text_from_pdf_ocr_error(self, mock_image_to_string, mock_convert_from_path):
		mock_img = MagicMock(spec=Image.Image)
		mock_convert_from_path.return_value = [mock_img]

		pdf_path = "/fake/path/to/invoice.pdf"
		with self.assertRaisesRegex(frappe.ValidationError, "Could not process PDF file"):
			extract_text_from_pdf(pdf_path)
		frappe.log_error.assert_called_once()

	def test_extract_text_from_pdf_empty_path(self):
		self.assertEqual(extract_text_from_pdf(""), "")

	# --- Test for extract_invoice_data ---
	@patch("erpnext.accounts.ai.invoice_parser.nlp", new_callable=MagicMock)
	def test_extract_invoice_data_success(self, mock_nlp):
		# Mock spaCy's Doc and Span objects
		mock_doc = MagicMock()
		mock_span_org = MagicMock()
		mock_span_org.label_ = "ORG"
		mock_span_org.text = "Example Vendor Inc."
		mock_span_date = MagicMock()
		mock_span_date.label_ = "DATE"
		mock_span_date.text = "2026-03-20"
		mock_doc.ents = [mock_span_org, mock_span_date]
		mock_nlp.return_value = mock_doc

		# Mock date parsing (simplified)
		mock_getdate = MagicMock(return_value=frappe.utils.getdate("2026-03-20"))
		frappe.utils.getdate = mock_getdate

		text = """
		Invoice from Example Vendor Inc.
		Date: 2026-03-20
		Total Amount: $1,234.56
		Grand Total: 1,234.56
		Amount Due: 1234.56
		Some other text.
		"""
		extracted_data = extract_invoice_data(text)

		self.assertEqual(extracted_data["vendor_name"], "Example Vendor Inc.")
		self.assertEqual(extracted_data["invoice_date"], "2026-03-20")
		self.assertEqual(extracted_data["total_amount"], 1234.56)
		self.assertEqual(extracted_data["line_items"], [])

	@patch("erpnext.accounts.ai.invoice_parser.nlp", new_callable=MagicMock)
	def test_extract_invoice_data_no_nlp(self, mock_nlp):
		mock_nlp.side_effect = ImportError("spaCy model not found") # Simulate nlp not being loaded
		frappe.log_error.reset_mock() # Reset mock to check its calls

		text = "Some text."
		with self.assertRaisesRegex(frappe.ValidationError, "NLP model not loaded"):
			extract_invoice_data(text)
		frappe.log_error.assert_called_once() # Ensure error logging happened

	@patch("erpnext.accounts.ai.invoice_parser.nlp", new_callable=MagicMock)
	def test_extract_invoice_data_empty_text(self, mock_nlp):
		mock_nlp.return_value = MagicMock() # Ensure nlp is mocked
		extracted_data = extract_invoice_data("")
		self.assertEqual(extracted_data, {})

	@patch("erpnext.accounts.ai.invoice_parser.nlp", new_callable=MagicMock)
	def test_extract_invoice_data_missing_fields(self, mock_nlp):
		mock_doc = MagicMock()
		mock_doc.ents = [] # No entities found
		mock_nlp.return_value = mock_doc

		text = "This invoice has no clear vendor, date, or amount."
		extracted_data = extract_invoice_data(text)

		self.assertIsNone(extracted_data["vendor_name"])
		self.assertIsNone(extracted_data["invoice_date"])
		self.assertIsNone(extracted_data["total_amount"])

	@patch("erpnext.accounts.ai.invoice_parser.nlp", new_callable=MagicMock)
	def test_extract_invoice_data_multiple_amounts(self, mock_nlp):
		mock_doc = MagicMock()
		mock_doc.ents = []
		mock_nlp.return_value = mock_doc

		text = """
		Subtotal: 1000.00
		Tax: 200.00
		Total Amount: 1200.00
		Grand Total: $1,200.00
		Amount Due: 1200.00
		"""
		extracted_data = extract_invoice_data(text)
		self.assertEqual(extracted_data["total_amount"], 1200.00) # Should pick the max

	# --- Test for process_invoice_file ---
	@patch("erpnext.accounts.ai.invoice_parser.extract_text_from_pdf")
	@patch("erpnext.accounts.ai.invoice_parser.pytesseract.image_to_string")
	@patch("erpnext.accounts.ai.invoice_parser.Image.open")
	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path")
	def test_process_invoice_file_pdf_success(self, mock_get_path, mock_img_open, mock_ocr_img, mock_extract_pdf):
		mock_get_path.return_value = "/tmp/invoice.pdf"
		mock_extract_pdf.return_value = "PDF Text Content"
		mock_file_doc = MagicMock()
		mock_file_doc.file_name = "invoice.pdf"
		mock_file_doc.file_url = "/files/invoice.pdf"

		# Mock the inner function of extract_invoice_data
		mock_extract_data = MagicMock(return_value={"vendor_name": "Test Vendor", "invoice_date": "2023-01-01", "total_amount": 100.0})
		with patch.object(erpnext.accounts.ai.invoice_parser, 'extract_invoice_data', mock_extract_data):
			result = process_invoice_file(mock_file_doc)

		mock_get_path.assert_called_once_with(mock_file_doc.file_url)
		mock_extract_pdf.assert_called_once_with("/tmp/invoice.pdf")
		mock_extract_data.assert_called_once_with("PDF Text Content")
		self.assertEqual(result, {"vendor_name": "Test Vendor", "invoice_date": "2023-01-01", "total_amount": 100.0})

	@patch("erpnext.accounts.ai.invoice_parser.extract_text_from_pdf")
	@patch("erpnext.accounts.ai.invoice_parser.pytesseract.image_to_string")
	@patch("erpnext.accounts.ai.invoice_parser.Image.open")
	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path")
	def test_process_invoice_file_image_success(self, mock_get_path, mock_img_open, mock_ocr_img, mock_extract_pdf):
		mock_get_path.return_value = "/tmp/invoice.png"
		mock_img_instance = MagicMock()
		mock_img_open.return_value = mock_img_instance
		mock_ocr_img.return_value = "Image Text Content"
		mock_file_doc = MagicMock()
		mock_file_doc.file_name = "invoice.png"
		mock_file_doc.file_url = "/files/invoice.png"

		mock_extract_data = MagicMock(return_value={"vendor_name": "Img Vendor", "invoice_date": "2023-01-02", "total_amount": 200.0})
		with patch.object(erpnext.accounts.ai.invoice_parser, 'extract_invoice_data', mock_extract_data):
			result = process_invoice_file(mock_file_doc)

		mock_get_path.assert_called_once_with(mock_file_doc.file_url)
		mock_img_open.assert_called_once_with("/tmp/invoice.png")
		mock_ocr_img.assert_called_once_with(mock_img_instance)
		mock_extract_pdf.assert_not_called() # Ensure PDF extractor is not called for images
		mock_extract_data.assert_called_once_with("Image Text Content")
		self.assertEqual(result, {"vendor_name": "Img Vendor", "invoice_date": "2023-01-02", "total_amount": 200.0})

	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path")
	def test_process_invoice_file_unsupported_type(self, mock_get_path):
		mock_get_path.return_value = "/tmp/invoice.docx"
		mock_file_doc = MagicMock()
		mock_file_doc.file_name = "invoice.docx"
		mock_file_doc.file_url = "/files/invoice.docx"

		with self.assertRaisesRegex(frappe.ValidationError, "Unsupported file type"):
			process_invoice_file(mock_file_doc)

	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path")
	def test_process_invoice_file_no_file_doc(self, mock_get_path):
		with self.assertRaisesRegex(frappe.ValidationError, "No file provided"):
			process_invoice_file(None)

	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path", return_value=None)
	def test_process_invoice_file_no_file_path(self, mock_get_path):
		mock_file_doc = MagicMock()
		mock_file_doc.file_url = "/files/invoice.pdf"
		with self.assertRaisesRegex(frappe.ValidationError, "Could not get local path"):
			process_invoice_file(mock_file_doc)

	@patch("erpnext.accounts.ai.invoice_parser.extract_text_from_pdf")
	@patch("erpnext.accounts.ai.invoice_parser.frappe.get_path")
	def test_process_invoice_file_empty_extracted_text(self, mock_get_path, mock_extract_pdf):
		mock_get_path.return_value = "/tmp/invoice.pdf"
		mock_extract_pdf.return_value = "" # Simulate no text extracted
		mock_file_doc = MagicMock()
		mock_file_doc.file_name = "invoice.pdf"
		mock_file_doc.file_url = "/files/invoice.pdf"

		result = process_invoice_file(mock_file_doc)

		self.assertEqual(result, {})
		frappe.log_error.assert_called_once_with("No text extracted from the file.", "Invoice Parser Warning")

if __name__ == "__main__":
	unittest.main()
