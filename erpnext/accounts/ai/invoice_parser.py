# Copyright (c) 2024, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
import pytesseract
from PIL import Image
import io
import re
import spacy

# Load the English NLP model
try:
	nlp = spacy.load("en_core_web_sm")
except OSError:
	frappe.log_error(
		"spaCy model 'en_core_web_sm' not found. Please install it by running:
python -m spacy download en_core_web_sm",
		"Invoice Parser Setup Error",
	)
	nlp = None # Set to None if not available


def extract_text_from_pdf(pdf_file_path: str) -> str:
	"""
	Extracts text from a PDF file using OCR.
	This function assumes that Tesseract OCR is installed and configured.
	It handles multi-page PDFs by converting each page to an image and then OCRing.
	"""
	if not pdf_file_path:
		return ""

	full_text = ""
	try:
		# Requires poppler-utils to convert PDF to images
		# This might be an external dependency not managed by pip
		from pdf2image import convert_from_path

		images = convert_from_path(pdf_file_path)
		for i, image in enumerate(images):
			# Use pytesseract to do OCR on the image
			text = pytesseract.image_to_string(image)
			full_text += f"--- Page {i+1} ---
{text}
"
	except ImportError:
		frappe.log_error(
			"pdf2image library not found. Please install it using: pip install pdf2image",
			"Invoice Parser Setup Error",
		)
		raise frappe.ValidationError("PDF processing library not found. Please install pdf2image.")
	except Exception as e:
		frappe.log_error(f"Error processing PDF file {pdf_file_path}: {e}", "Invoice Parser Error")
		raise frappe.ValidationError(f"Could not process PDF file: {e}")

	return full_text


def extract_invoice_data(text: str) -> dict:
	"""
	Parses the extracted text to identify key invoice fields
	using NLP and regular expressions.
	"""
	if not text:
		return {}

	if not nlp:
		raise frappe.ValidationError("NLP model not loaded. Cannot extract invoice data.")

	doc = nlp(text)

	extracted_data = {
		"vendor_name": None,
		"invoice_date": None,
		"total_amount": None,
		"line_items": [], # Placeholder for line item extraction
	}

	# Simple extraction logic (can be greatly improved with more sophisticated NLP/regex)

	# Vendor Name: Look for common company indicators or named entities labeled as ORG
	# This is a very basic approach and might require a list of known vendors or more context
	for ent in doc.ents:
		if ent.label_ == "ORG":
			# Heuristic: If it's the first ORG found and looks like a company name
			# This is highly unreliable and needs improvement.
			if not extracted_data["vendor_name"]:
				extracted_data["vendor_name"] = ent.text.strip()
				# break # Uncomment if you want to take only the first ORG

	# Invoice Date: Look for date patterns
	# More robust date parsing would be needed for various formats
	date_patterns = [
		r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}",  # DD-MM-YYYY, DD/MM/YY, DD.MM.YYYY etc.
		r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[.-]?\s*\d{1,2}[.-]?\s*\d{2,4}", # Mon DD, YYYY
		r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2,4}", # DD Mon YYYY
	]
	for pattern in date_patterns:
		match = re.search(pattern, text)
		if match:
			date_str = match.group(0)
			# Attempt to parse the date, could use dateutil.parser for more robustness
			try:
				# Basic parsing, needs to handle different separators and formats
				# This is a simplification, a real-world scenario would need more robust parsing
				if re.match(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', date_str):
					parsed_date = frappe.utils.getdate(date_str.replace('/', '-').replace('.', '-'))
					if parsed_date:
						extracted_data["invoice_date"] = parsed_date.strftime('%Y-%m-%d')
						break # Take the first valid date found
				elif re.match(r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2,4}', date_str, re.IGNORECASE):
					# Example: "15 May 2023"
					parsed_date = frappe.utils.getdate(date_str)
					if parsed_date:
						extracted_data["invoice_date"] = parsed_date.strftime('%Y-%m-%d')
						break
			except Exception:
				pass # Ignore if parsing fails for this format

	# Total Amount: Look for currency symbols and large numbers, often near "Total", "Grand Total", "Amount Due"
	# This is highly heuristic and prone to errors. A more robust approach would involve
	# looking for patterns near keywords like 'Total', 'Balance Due', 'Grand Total', etc.
	# Consider common currency symbols (£, $, €, ¥) and number formats (with commas, decimals)
	amount_patterns = [
		r"grand total[:\s]*([\d,]+\.?\d*)",
		r"total[:\s]*([\d,]+\.?\d*)",
		r"balance due[:\s]*([\d,]+\.?\d*)",
		r"amount due[:\s]*([\d,]+\.?\d*)",
		r"total amount[:\s]*([\d,]+\.?\d*)",
	]
	potential_amounts = []
	for pattern in amount_patterns:
		matches = re.findall(pattern, text, re.IGNORECASE)
		for match in matches:
			try:
				# Remove commas and convert to float
				amount_str = match.replace(',', '')
				potential_amounts.append(float(amount_str))
			except ValueError:
				pass # Ignore if conversion fails

	if potential_amounts:
		# Heuristic: Take the largest amount found as the total amount. This is a simplification.
		# A better approach might involve context-aware extraction or machine learning models trained on invoices.
		extracted_data["total_amount"] = max(potential_amounts)

	# TODO: Implement Line Item Extraction
	# This is significantly more complex and would likely involve
	# identifying tabular data, parsing rows, and extracting item descriptions, quantities, rates, and amounts.
	# It might require more specialized NLP models or rule-based systems.

	frappe.log_info(f"Extracted data: {extracted_data}", "Invoice Parser Output")
	return extracted_data

def process_invoice_file(file_doc: frappe.Document) -> dict:
	"""
	Main function to process an uploaded file (PDF or image)
	and extract invoice data.
	"""
	if not file_doc:
		frappe.throw(_("No file provided for processing."))

	file_url = file_doc.file_url
	file_path = frappe.get_path(file_url) # Get local path of the attached file

	if not file_path:
		frappe.throw(_("Could not get local path for file: {0}").format(file_url))

	extracted_text = ""
	if file_doc.file_name.lower().endswith(".pdf"):
		extracted_text = extract_text_from_pdf(file_path)
	elif file_doc.file_name.lower().endswith((".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".gif")):
		# For images, use pytesseract directly
		try:
			img = Image.open(file_path)
			extracted_text = pytesseract.image_to_string(img)
		except Exception as e:
			frappe.log_error(f"Error processing image file {file_path}: {e}", "Invoice Parser Error")
			raise frappe.ValidationError(f"Could not process image file: {e}")
	else:
		raise frappe.ValidationError(_("Unsupported file type. Please upload PDF, PNG, or JPG files."))

	if not extracted_text:
		frappe.log_error("No text extracted from the file.", "Invoice Parser Warning")
		return {}

	invoice_data = extract_invoice_data(extracted_text)
	return invoice_data
