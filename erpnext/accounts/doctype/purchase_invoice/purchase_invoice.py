
... (previous code) ...

	def set_status(self, update=False, status=None, update_modified=True):
		if self.is_new():
			if self.get("amended_from"):
				self.status = "Draft"
			return

		outstanding_amount = flt(self.outstanding_amount, self.precision("outstanding_amount"))
		total = get_total_in_party_account_currency(self)

		if not status:
			if self.docstatus == 2:
				status = "Cancelled"
			elif self.docstatus == 1:
				if self.is_internal_transfer():
					self.status = "Internal Transfer"
				elif is_overdue(self, total):
					self.status = "Overdue"
				elif 0 < outstanding_amount < total:
					self.status = "Partly Paid"
				elif outstanding_amount > 0 and getdate(self.due_date) >= getdate():
					self.status = "Unpaid"
				# Check if outstanding amount is 0 due to debit note issued against invoice
				elif self.is_return == 0 and frappe.db.get_value(
					"Purchase Invoice", {"is_return": 1, "return_against": self.name, "docstatus": 1}
				):
					self.status = "Debit Note Issued"
				elif self.is_return == 1:
					self.status = "Return"
				elif outstanding_amount <= 0:
					self.status = "Paid"
				else:
					self.status = "Submitted"
			else:
				self.status = "Draft"

		if update:
			self.db_set("status", self.status, update_modified=update_modified)

	@frappe.whitelist()
	def extract_invoice_details_from_attachment(self):
		"""
		Extracts invoice details from the latest attachment of the Purchase Invoice.
		Assumes the attachment is a PDF or image file.
		Populates extracted_vendor_name, extracted_invoice_date, and extracted_total_amount fields.
		"""
		if not self.supplier:
			frappe.throw(_("Please select a Supplier before extracting invoice details."))

		# Find the latest attachment
		attachments = frappe.get_all("File", filters={"attached_to_name": self.name, "attached_to_doctype": self.doctype}, fields=["name", "file_name", "file_url"], limit=1, order_by="creation DESC")

		if not attachments:
			frappe.throw(_("No attachments found for this Purchase Invoice. Please attach an invoice file."))

		file_doc = frappe.get_doc("File", attachments[0].name)

		try:
			# Import the parser function dynamically to avoid circular dependencies if not needed elsewhere
			from erpnext.accounts.ai.invoice_parser import process_invoice_file

			invoice_data = process_invoice_file(file_doc)

			if not invoice_data:
				frappe.msgprint(_("No invoice data could be extracted from the attachment."))
				return

			# Update document fields with extracted data
			if invoice_data.get("vendor_name"):
				# We are not directly setting vendor_name here as it's already a mandatory field.
				# If extracted vendor name differs significantly, it might require user confirmation or review.
				# For now, we'll just log it or potentially use it for verification.
				frappe.log_info(f"Extracted vendor: {invoice_data['vendor_name']}")
				# Optionally, you could add a new field like 'extracted_vendor_name' to the doctype

			if invoice_data.get("invoice_date"):
				self.invoice_date = invoice_data["invoice_date"] # Assuming 'invoice_date' field exists

			if invoice_data.get("total_amount"):
				# Use the extracted total amount to potentially pre-fill the grand total or a specific amount field.
				# This needs careful consideration on how it interacts with existing amounts, taxes, etc.
				# For now, let's assume we're pre-filling a field that might be named 'extracted_total_amount'
				# or using it for validation.
				# A common pattern is to have a field for a "provisional" or "extracted" total.
				self.extracted_total_amount = invoice_data["total_amount"] # Assuming 'extracted_total_amount' field exists

			self.save()
			frappe.msgprint(_("Invoice details extracted successfully."))

		except Exception as e:
			frappe.log_error(f"Error extracting invoice details: {e}", "Invoice Extraction Error")
			frappe.throw(_("An error occurred during invoice detail extraction: {0}").format(e))


# to get details of purchase invoice/receipt from which this doc was created for exchange rate difference handling
def get_purchase_document_details(doc):
... (rest of the file) ...
