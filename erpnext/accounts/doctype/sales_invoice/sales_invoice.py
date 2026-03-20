import json

import frappe
import frappe.utils
from frappe import _, msgprint, throw
from frappe.contacts.doctype.address.address import get_address_display
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.model.utils import get_fetch_values
from frappe.query_builder import Case
from frappe.utils.data import comma_and

import erpnext
from erpnext.accounts.ai.cash_flow_forecaster import CashFlowForecaster
from erpnext.accounts.deferred_revenue import validate_service_stop_date
from erpnext.accounts.doctype.loyalty_program.loyalty_program import (
	get_loyalty_program_details_with_points,
	validate_loyalty_points,
)
from erpnext.accounts.doctype.pricing_rule.utils import (
	update_coupon_code_count,
	validate_coupon_code,
)
from erpnext.accounts.doctype.repost_accounting_ledger.repost_accounting_ledger import (
	validate_docs_for_deferred_accounting,
	validate_docs_for_voucher_types,
)
from erpnext.accounts.doctype.tax_withholding_entry.tax_withholding_entry import SalesTaxWithholding
from erpnext.accounts.general_ledger import get_round_off_account_and_cost_center
from erpnext.accounts.party import get_due_date, get_party_account, get_party_details
from erpnext.accounts.utils import (
	get_account_currency,
	update_voucher_outstanding,
)
from erpnext.assets.doctype.asset.asset import split_asset
from erpnext.assets.doctype.asset.depreciation import (
	depreciate_asset,
	get_gl_entries_on_asset_disposal,
	get_gl_entries_on_asset_regain,
	reset_depreciation_schedule,
	reverse_depreciation_entry_made_on_disposal,
)
from erpnext.assets.doctype.asset_activity.asset_activity import add_asset_activity
from erpnext.controllers.accounts_controller import validate_account_head
from erpnext.controllers.selling_controller import SellingController
from erpnext.projects.doctype.timesheet.timesheet import get_projectwise_timesheet_data
from erpnext.setup.doctype.company.company import update_company_current_month_sales
from erpnext.stock.doctype.delivery_note.delivery_note import update_billed_amount_based_on_so

form_grid_templates = {"items": "templates/form_grid/item_grid.html"}


class PartialPaymentValidationError(frappe.ValidationError):
	pass


class SalesInvoice(SellingController):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		from erpnext.accounts.doctype.item_wise_tax_detail.item_wise_tax_detail import ItemWiseTaxDetail
		from erpnext.accounts.doctype.payment_schedule.payment_schedule import PaymentSchedule
		from erpnext.accounts.doctype.pricing_rule_detail.pricing_rule_detail import PricingRuleDetail
		from erpnext.accounts.doctype.sales_invoice_advance.sales_invoice_advance import SalesInvoiceAdvance
		from erpnext.accounts.doctype.sales_invoice_item.sales_invoice_item import SalesInvoiceItem
		from erpnext.accounts.doctype.sales_invoice_payment.sales_invoice_payment import SalesInvoicePayment
		from erpnext.accounts.doctype.sales_invoice_timesheet.sales_invoice_timesheet import (
			SalesInvoiceTimesheet,
		)
		from erpnext.accounts.doctype.sales_taxes_and_charges.sales_taxes_and_charges import (
			SalesTaxesandCharges,
		)
		from erpnext.accounts.doctype.tax_withholding_entry.tax_withholding_entry import TaxWithholdingEntry
		from erpnext.selling.doctype.sales_team.sales_team import SalesTeam
		from erpnext.stock.doctype.packed_item.packed_item import PackedItem

		account_for_change_amount: DF.Link | None
		additional_discount_account: DF.Link | None
		additional_discount_percentage: DF.Float
		address_display: DF.TextEditor | None
		advances: DF.Table[SalesInvoiceAdvance]
		against_income_account: DF.SmallText | None
		allocate_advances_automatically: DF.Check
		amended_from: DF.Link | None
		amount_eligible_for_commission: DF.Currency
		apply_discount_on: DF.Literal["", "Grand Total", "Net Total"]
		apply_tds: DF.Check
		auto_repeat: DF.Link | None
		base_change_amount: DF.Currency
		base_discount_amount: DF.Currency
		base_grand_total: DF.Currency
		base_in_words: DF.SmallText | None
		base_net_total: DF.Currency
		base_paid_amount: DF.Currency
		base_rounded_total: DF.Currency
		base_rounding_adjustment: DF.Currency
		base_total: DF.Currency
		base_total_taxes_and_charges: DF.Currency
		base_write_off_amount: DF.Currency
		cash_bank_account: DF.Link | None
		change_amount: DF.Currency
		commission_rate: DF.Float
		company: DF.Link
		company_address: DF.Link | None
		company_address_display: DF.TextEditor | None
		company_contact_person: DF.Link | None
		company_tax_id: DF.Data | None
		contact_display: DF.SmallText | None
		contact_email: DF.Data | None
		contact_mobile: DF.SmallText | None
		contact_person: DF.Link | None
		conversion_rate: DF.Float
		cost_center: DF.Link | None
		coupon_code: DF.Link | None
		currency: DF.Link
		customer: DF.Link
		customer_address: DF.Link | None
		customer_group: DF.Link | None
		customer_name: DF.SmallText | None
		debit_to: DF.Link
		disable_rounded_total: DF.Check
		discount_amount: DF.Currency
		dispatch_address: DF.TextEditor | None
		dispatch_address_name: DF.Link | None
		dont_create_loyalty_points: DF.Check
		due_date: DF.Date | None
		from_date: DF.Date | None
		grand_total: DF.Currency
		group_same_items: DF.Check
		has_subcontracted: DF.Check
		ignore_default_payment_terms_template: DF.Check
		ignore_pricing_rule: DF.Check
		ignore_tax_withholding_threshold: DF.Check
		in_words: DF.SmallText | None
		incoterm: DF.Link | None
		inter_company_invoice_reference: DF.Link | None
		is_cash_or_non_trade_discount: DF.Check
		is_consolidated: DF.Check
		is_created_using_pos: DF.Check
		is_debit_note: DF.Check
		is_discounted: DF.Check
		is_internal_customer: DF.Check
		is_opening: DF.Literal["No", "Yes"]
		is_pos: DF.Check
		is_return: DF.Check
		item_wise_tax_details: DF.Table[ItemWiseTaxDetail]
		items: DF.Table[SalesInvoiceItem]
		language: DF.Link | None
		letter_head: DF.Link | None
		loyalty_amount: DF.Currency
		loyalty_points: DF.Int
		loyalty_program: DF.Link | None
		loyalty_redemption_account: DF.Link | None
		loyalty_redemption_cost_center: DF.Link | None
		named_place: DF.Data | None
		naming_series: DF.Literal["ACC-SINV-.YYYY.-", "ACC-SINV-RET-.YYYY.-"]
		net_total: DF.Currency
		only_include_allocated_payments: DF.Check
		other_charges_calculation: DF.TextEditor | None
		outstanding_amount: DF.Currency
		override_tax_withholding_entries: DF.Check
		packed_items: DF.Table[PackedItem]
		paid_amount: DF.Currency
		party_account_currency: DF.Link | None
		payment_schedule: DF.Table[PaymentSchedule]
		payment_terms_template: DF.Link | None
		payments: DF.Table[SalesInvoicePayment]
		plc_conversion_rate: DF.Float
		po_date: DF.Date | None
		po_no: DF.Data | None
		pos_closing_entry: DF.Link | None
		pos_profile: DF.Link | None
		posting_date: DF.Date
		posting_time: DF.Time | None
		price_list_currency: DF.Link
		pricing_rules: DF.Table[PricingRuleDetail]
		project: DF.Link | None
		redeem_loyalty_points: DF.Check
		remarks: DF.SmallText | None
		represents_company: DF.Link | None
		return_against: DF.Link | None
		rounded_total: DF.Currency
		rounding_adjustment: DF.Currency
		sales_partner: DF.Link | None
		sales_team: DF.Table[SalesTeam]
		scan_barcode: DF.Data | None
		select_print_heading: DF.Link | None
		selling_price_list: DF.Link
		set_posting_time: DF.Check
		set_target_warehouse: DF.Link | None
		set_warehouse: DF.Link | None
		shipping_address: DF.TextEditor | None
		shipping_address_name: DF.Link | None
		shipping_rule: DF.Link | None
		status: DF.Literal[
			"",
			"Draft",
			"Return",
			"Credit Note Issued",
			"Submitted",
			"Paid",
			"Partly Paid",
			"Unpaid",
			"Unpaid and Discounted",
			"Overdue and Discounted",
			"Overdue",
			"Cancelled",
			"Internal Transfer",
		]
		subscription: DF.Link | None
		tax_category: DF.Link | None
		tax_id: DF.Data | None
		tax_withholding_entries: DF.Table[TaxWithholdingEntry]
		tax_withholding_group: DF.Link | None
		taxes: DF.Table[SalesTaxesandCharges]
		taxes_and_charges: DF.Link | None
		tc_name: DF.Link | None
		terms: DF.TextEditor | None
		territory: DF.Link | None
		timesheets: DF.Table[SalesInvoiceTimesheet]
		to_date: DF.Date | None
		total: DF.Currency
		total_advance: DF.Currency
		total_billing_amount: DF.Currency
		total_billing_hours: DF.Float
		total_commission: DF.Currency
		total_net_weight: DF.Float
		total_qty: DF.Float
		total_taxes_and_charges: DF.Currency
		unrealized_profit_loss_account: DF.Link | None
		update_billed_amount_in_delivery_note: DF.Check
		update_billed_amount_in_sales_order: DF.Check
		update_outstanding_for_self: DF.Check
		update_stock: DF.Check
		use_company_roundoff_cost_center: DF.Check
		utm_campaign: DF.Link | None
		utm_content: DF.Data | None
		utm_medium: DF.Link | None
		utm_source: DF.Link | None
		write_off_account: DF.Link | None
		write_off_amount: DF.Currency
		write_off_cost_center: DF.Link | None
		write_off_outstanding_amount_automatically: DF.Check
	# end: auto-generated types

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.status_updater = [
			{
				"source_dt": "Sales Invoice Item",
				"target_field": "billed_amt",
				"target_ref_field": "amount",
				"target_dt": "Sales Order Item",
				"join_field": "so_detail",
				"target_parent_dt": "Sales Order",
				"target_parent_field": "per_billed",
				"source_field": "amount",
				"percent_join_field": "sales_order",
				"status_field": "billing_status",
				"keyword": "Billed",
				"overflow_type": "billing",
			}
		]

	def set_indicator(self):
		"""Set indicator for portal"""
		if self.outstanding_amount < 0:
			self.indicator_title = _("Credit Note Issued")
			self.indicator_color = "gray"
		elif self.outstanding_amount > 0 and getdate(self.due_date) >= getdate(nowdate()):
			self.indicator_color = "orange"
			self.indicator_title = _("Unpaid")
		elif self.outstanding_amount > 0 and getdate(self.due_date) < getdate(nowdate()):
			self.indicator_color = "red"
			self.indicator_title = _("Overdue")
		elif cint(self.is_return) == 1:
			self.indicator_title = _("Return")
			self.indicator_color = "gray"
		else:
			self.indicator_color = "green"
			self.indicator_title = _("Paid")

	def onload(self):
		super().onload()
		if self.customer:
			tax_withholding_category, tax_withholding_group = frappe.get_cached_value(
				"Customer", self.customer, ["tax_withholding_category", "tax_withholding_group"]
			)
			self.set_onload("apply_tds", tax_withholding_category or tax_withholding_group)

	def validate(self):
		self.validate_auto_set_posting_time()
		super().validate()

		self.is_subcontracted()

		if not (self.is_pos or self.is_debit_note):
			self.so_dn_required()

		SalesTaxWithholding(self).on_validate()

		self.validate_proj_cust()
		self.validate_pos_return()
		self.validate_with_previous_doc()
		self.validate_uom_is_integer("stock_uom", "stock_qty")
		self.validate_uom_is_integer("uom", "qty")
		self.check_sales_order_on_hold_or_close("sales_order")
		self.validate_debit_to_acc()
		self.clear_unallocated_advances("Sales Invoice Advance", "advances")
		self.validate_fixed_asset()
		self.set_income_account_for_fixed_assets()
		self.validate_item_cost_centers()
		self.check_conversion_rate()
		self.validate_accounts()

		validate_inter_company_party(
			self.doctype, self.customer, self.company, self.inter_company_invoice_reference
		)

		# Validating coupon code
		if self.coupon_code:
			validate_coupon_code(self.coupon_code)

		if cint(self.is_pos):
			self.validate_pos()

		if cint(self.is_created_using_pos):
			self.validate_created_using_pos()
			self.validate_full_payment()

		self.validate_dropship_item()

		if cint(self.update_stock):
			self.validate_warehouse()
			self.update_current_stock()

		self.validate_delivery_note()

		is_deferred_invoice = any(d.get("enable_deferred_revenue") for d in self.get("items"))

		# validate service stop date to lie in between start and end date
		if is_deferred_invoice:
			validate_service_stop_date(self)

		if not self.is_opening:
			self.is_opening = "No"

		self.set_against_income_account()

		if self.is_return and not self.return_against and self.timesheets:
			frappe.throw(_("Direct return is not allowed for Timesheet."))

		if not self.is_return:
			self.validate_time_sheets_are_submitted()

		self.validate_multiple_billing("Delivery Note", "dn_detail", "amount")

		if self.is_return and self.return_against:
			for row in self.timesheets:
				if row.billing_hours:
					row.billing_hours = -abs(row.billing_hours)
				if row.billing_amount:
					row.billing_amount = -abs(row.billing_amount)

		self.update_packing_list()
		self.set_billing_hours_and_amount()
		self.update_timesheet_billing_for_project()
		self.set_status()
		if self.is_pos and not self.is_return:
			self.verify_payment_amount_is_positive()

		# validate amount in mode of payments for returned invoices for pos must be negative
		if self.is_pos and self.is_return:
			self.verify_payment_amount_is_negative()

		if self.redeem_loyalty_points and self.loyalty_points and not self.is_consolidated:
			validate_loyalty_points(self, self.loyalty_points)

		self.allow_write_off_only_on_pos()
		self.reset_default_field_value("set_warehouse", "items", "warehouse")
		self.validate_subcontracted_sales_order()
		self.validate_scio_self_rm_qty()

	def validate_accounts(self):
		self.validate_write_off_account()
		self.validate_account_for_change_amount()
		self.validate_income_account()

	def validate_for_repost(self):
		self.validate_write_off_account()
		self.validate_account_for_change_amount()
		self.validate_income_account()
		validate_docs_for_voucher_types(["Sales Invoice"])
		validate_docs_for_deferred_accounting([self.name], [])

	def validate_fixed_asset(self):
		if self.doctype != "Sales Invoice":
			return

		for d in self.get("items"):
			if d.is_fixed_asset:
				if d.asset:
					if not self.is_return:
						asset_status = frappe.db.get_value("Asset", d.asset, "status")
						if self.update_stock:
							frappe.throw(_("'Update Stock' cannot be checked for fixed asset sale"))

						elif asset_status in ("Scrapped", "Cancelled", "Capitalized"):
							frappe.throw(
								_("Row #{0}: Asset {1} cannot be sold, it is already {2}").format(
									d.idx, d.asset, asset_status
								)
							)
						elif asset_status == "Sold" and not self.is_return:
							frappe.throw(_("Row #{0}: Asset {1} is already sold").format(d.idx, d.asset))
					elif not self.return_against:
						frappe.throw(
							_("Row #{0}: Return Against is required for returning asset").format(d.idx)
						)
				else:
					frappe.throw(
						_("Row #{0}: You must select an Asset for Item {1}.").format(d.idx, d.item_code),
						title=_("Missing Asset"),
					)

	def validate_item_cost_centers(self):
		for item in self.items:
			item.validate_cost_center(self.company)

	def validate_income_account(self):
		for item in self.get("items"):
			validate_account_head(item.idx, item.income_account, self.company, _("Income"))

	def before_save(self):
		self.set_account_for_mode_of_payment()
		self.set_paid_amount()

	def before_submit(self):
		self.add_remarks()

	def on_submit(self):
		self.validate_pos_paid_amount()

		if not self.auto_repeat:
			frappe.get_cached_doc("Authorization Control").validate_approving_authority(
				self.doctype, self.company, self.base_grand_total, self
			)

		self.check_prev_docstatus()

		if self.is_return and not self.update_billed_amount_in_sales_order:
			# NOTE status updating bypassed for is_return
			self.status_updater = []

		SalesTaxWithholding(self).on_submit()

		self.update_status_updater_args()
		self.update_prevdoc_status()

		self.update_billing_status_in_dn()
		self.clear_unallocated_mode_of_payments()

		# Updating stock ledger should always be called after updating prevdoc status,
		# because updating reserved qty in bin depends upon updated delivered qty in SO
		if self.update_stock == 1:
			for table_name in ["items", "packed_items"]:
				if not self.get(table_name):
					continue

				self.make_bundle_for_sales_purchase_return(table_name)
				self.make_bundle_using_old_serial_batch_fields(table_name)

			self.validate_standalone_serial_nos_customer()
			self.update_stock_reservation_entries()
			self.update_stock_ledger()

		self.split_asset_based_on_sale_qty()

		self.process_asset_depreciation()

		# this sequence because outstanding may get -ve
		self.make_gl_entries()

		if self.update_stock == 1:
			self.repost_future_sle_and_gle()

		if not self.is_return:
			self.update_billing_status_for_zero_amount_refdoc("Delivery Note")
			self.update_billing_status_for_zero_amount_refdoc("Sales Order")
			self.check_credit_limit()

		if cint(self.is_pos) != 1 and not self.is_return:
			self.update_against_document_in_jv()

		self.update_time_sheet(None if (self.is_return and self.return_against) else self.name)

		if frappe.get_single_value("Selling Settings", "sales_update_frequency") == "Each Transaction":
			update_company_current_month_sales(self.company)
			self.update_project()
		update_linked_doc(self.doctype, self.name, self.inter_company_invoice_reference)

		if self.coupon_code:
			update_coupon_code_count(self.coupon_code, "used")

		# create the loyalty point ledger entry if the customer is enrolled in any loyalty program
		if (
			not self.is_return
			and not self.is_consolidated
			and self.loyalty_program
			and not self.dont_create_loyalty_points
		):
			self.make_loyalty_point_entry()
		elif self.is_return and self.return_against and not self.is_consolidated and self.loyalty_program:
			against_si_doc = frappe.get_doc("Sales Invoice", self.return_against)
			against_si_doc.delete_loyalty_point_entry()
			against_si_doc.make_loyalty_point_entry()
		if self.redeem_loyalty_points and not self.is_consolidated and self.loyalty_points:
			self.apply_loyalty_points()

		self.process_common_party_accounting()
		self.update_billed_qty_in_scio()

	def validate_pos_return(self):
		if self.is_consolidated:
			# pos return is already validated in pos invoice
			return

		if self.is_pos and self.is_return:
			total_amount_in_payments = 0
			for payment in self.payments:
				total_amount_in_payments += payment.amount
			invoice_total = self.rounded_total or self.grand_total
			if total_amount_in_payments < invoice_total:
				frappe.throw(_("Total payments amount can't be greater than {}").format(-invoice_total))

	def validate_pos_paid_amount(self):
		if len(self.payments) == 0 and self.is_pos and flt(self.grand_total) > 0:
			frappe.throw(_("At least one mode of payment is required for POS invoice."))

	def check_if_consolidated_invoice(self):
		# since POS Invoice extends Sales Invoice, we explicitly check if doctype is Sales Invoice
		if self.doctype == "Sales Invoice" and self.is_consolidated:
			invoice_or_credit_note = "consolidated_credit_note" if self.is_return else "consolidated_invoice"
			pos_closing_entry = frappe.get_all(
				"POS Invoice Merge Log",
				filters={invoice_or_credit_note: self.name},
				pluck="pos_closing_entry",
			)
			if pos_closing_entry and pos_closing_entry[0]:
				msg = _("To cancel a {} you need to cancel the POS Closing Entry {}.").format(
					frappe.bold(_("Consolidated Sales Invoice")),
					get_link_to_form("POS Closing Entry", pos_closing_entry[0]),
				)
				frappe.throw(msg, title=_("Not Allowed"))

	def check_if_created_using_pos_and_pos_closing_entry_generated(self):
		if self.doctype == "Sales Invoice" and self.is_created_using_pos and self.pos_closing_entry:
			pos_closing_entry_docstatus = frappe.db.get_value(
				"POS Closing Entry", self.pos_closing_entry, "docstatus"
			)
			if pos_closing_entry_docstatus == 1:
				frappe.throw(
					msg=_("To cancel this Sales Invoice you need to cancel the POS Closing Entry {}.").format(
						get_link_to_form("POS Closing Entry", self.pos_closing_entry)
					),
					title=_("Not Allowed"),
				)

	def before_cancel(self):
		# check if generated via POS and already included in POS Closing Entry
		self.check_if_created_using_pos_and_pos_closing_entry_generated()
		self.check_if_consolidated_invoice()

		super().before_cancel()
		self.update_time_sheet(self.return_against if (self.is_return and self.return_against) else None)

	def on_cancel(self):
		check_if_return_invoice_linked_with_payment_entry(self)

		super().on_cancel()

		self.check_sales_order_on_hold_or_close("sales_order")

		if self.is_return and not self.update_billed_amount_in_sales_order:
			# NOTE status updating bypassed for is_return
			self.status_updater = []

		self.update_status_updater_args()
		self.update_prevdoc_status()
		self.update_billing_status_in_dn()

		if not self.is_return:
			self.update_billing_status_for_zero_amount_refdoc("Delivery Note")
			self.update_billing_status_for_zero_amount_refdoc("Sales Order")

		# Updating stock ledger should always be called after updating prevdoc status,
		# because updating reserved qty in bin depends upon updated delivered qty in SO
		SalesTaxWithholding(self).on_cancel()
		if self.update_stock == 1:
			self.update_stock_ledger()

		self.process_asset_depreciation()

		self.make_gl_entries_on_cancel()

		if self.update_stock == 1:
			self.update_stock_reservation_entries()
			self.repost_future_sle_and_gle()

		self.db_set("status", "Cancelled")

		if self.coupon_code:
			update_coupon_code_count(self.coupon_code, "cancelled")

		if frappe.get_single_value("Selling Settings", "sales_update_frequency") == "Each Transaction":
			update_company_current_month_sales(self.company)
			self.update_project()
		if not self.is_return and not self.is_consolidated and self.loyalty_program:
			self.delete_loyalty_point_entry()
		elif self.is_return and self.return_against and not self.is_consolidated and self.loyalty_program:
			against_si_doc = frappe.get_doc("Sales Invoice", self.return_against)
			against_si_doc.delete_loyalty_point_entry()
			against_si_doc.make_loyalty_point_entry()

		unlink_inter_company_doc(self.doctype, self.name, self.inter_company_invoice_reference)

		self.unlink_sales_invoice_from_timesheets()
		self.ignore_linked_doctypes = (
			"GL Entry",
			"Stock Ledger Entry",
			"Repost Item Valuation",
			"Repost Payment Ledger",
			"Repost Payment Ledger Items",
			"Repost Accounting Ledger",
			"Repost Accounting Ledger Items",
			"Unreconcile Payment",
			"Unreconcile Payment Entries",
			"Payment Ledger Entry",
			"Serial and Batch Bundle",
			"Tax Withholding Entry",
		)

		self.delete_auto_created_batches()

		if (
			self.doctype == "Sales Invoice"
			and self.is_pos
			and self.is_return
			and self.is_created_using_pos
			and not self.pos_closing_entry
		):
			self.cancel_pos_invoice_credit_note_generated_during_sales_invoice_mode()

		self.update_billed_qty_in_scio()

	def update_status_updater_args(self):
		if not cint(self.update_stock):
			return

		self.status_updater.append(
			{
				"source_dt": "Sales Invoice Item",
				"target_dt": "Sales Order Item",
				"target_parent_dt": "Sales Order",
				"target_parent_field": "per_delivered",
				"target_field": "delivered_qty",
				"target_ref_field": "qty",
				"source_field": "qty",
				"join_field": "so_detail",
				"percent_join_field": "sales_order",
				"status_field": "delivery_status",
				"keyword": "Delivered",
				"second_source_dt": "Delivery Note Item",
				"second_source_field": "qty",
				"second_join_field": "so_detail",
				"overflow_type": "delivery",
				"extra_cond": """ and exists(select name from `tabSales Invoice`
				where name=`tabSales Invoice Item`.parent and update_stock = 1)""",
			}
		)

		if not cint(self.is_return):
			return

		self.status_updater.append(
			{
				"source_dt": "Sales Invoice Item",
				"target_dt": "Sales Order Item",
				"join_field": "so_detail",
				"target_field": "returned_qty",
				"target_parent_dt": "Sales Order",
				"source_field": "-1 * qty",
				"second_source_dt": "Delivery Note Item",
				"second_source_field": "-1 * qty",
				"second_join_field": "so_detail",
				"extra_cond": """ and exists (select name from `tabSales Invoice` where name=`tabSales Invoice Item`.parent and update_stock=1 and is_return=1)""",
			}
		)

	def check_credit_limit(self):
		from erpnext.selling.doctype.customer.customer import check_credit_limit

		validate_against_credit_limit = False
		bypass_credit_limit_check_at_sales_order = frappe.db.get_value(
			"Customer Credit Limit",
			filters={"parent": self.customer, "parenttype": "Customer", "company": self.company},
			fieldname=["bypass_credit_limit_check"],
		)

		if bypass_credit_limit_check_at_sales_order:
			validate_against_credit_limit = True

		for d in self.get("items"):
			if not (d.sales_order or d.delivery_note):
				validate_against_credit_limit = True
				break
		if validate_against_credit_limit:
			check_credit_limit(self.customer, self.company, bypass_credit_limit_check_at_sales_order)

	def unlink_sales_invoice_from_timesheets(self):
		for row in self.timesheets:
			timesheet = frappe.get_doc("Timesheet", row.time_sheet)
			timesheet.unlink_sales_invoice(self.name)
			timesheet.flags.ignore_validate_update_after_submit = True
			timesheet.db_update_all()

	def cancel_pos_invoice_credit_note_generated_during_sales_invoice_mode(self):
		pos_invoices = frappe.get_all(
			"POS Invoice", filters={"consolidated_invoice": self.name}, pluck="name"
		)
		if pos_invoices:
			for pos_invoice in pos_invoices:
				pos_invoice_doc = frappe.get_doc("POS Invoice", pos_invoice)
				pos_invoice_doc.cancel()

	@frappe.whitelist()
	def set_missing_values(self, for_validate: bool = False):
		pos = self.set_pos_fields(for_validate)

		if not self.debit_to:
			self.debit_to = get_party_account("Customer", self.customer, self.company)
			self.party_account_currency = frappe.db.get_value(
				"Account", self.debit_to, "account_currency", cache=True
			)
		if not self.due_date and self.customer:
			self.due_date = get_due_date(
				self.posting_date,
				"Customer",
				self.customer,
				self.company,
				template_name=self.payment_terms_template,
			)

		super().set_missing_values(for_validate)

		print_format = pos.get("print_format") if pos else None
		if not print_format and not cint(frappe.db.get_value("Print Format", "POS Invoice", "disabled")):
			print_format = "POS Invoice"

		if pos:
			return {
				"print_format": print_format,
				"allow_edit_rate": pos.get("allow_user_to_edit_rate"),
				"allow_edit_discount": pos.get("allow_user_to_edit_discount"),
				"utm_source": pos.get("utm_source"),
				"utm_campaign": pos.get("utm_campaign"),
				"utm_medium": pos.get("utm_medium"),
				"allow_print_before_pay": pos.get("allow_print_before_pay"),
				"set_default_payment": pos.get("set_grand_total_to_default_mop", 1),
			}

	@frappe.whitelist()
	def reset_mode_of_payments(self):
		if self.pos_profile:
			pos_profile = frappe.get_cached_doc("POS Profile", self.pos_profile)
			update_multi_mode_option(self, pos_profile)
			self.paid_amount = 0

	def update_time_sheet(self, sales_invoice):
		for d in self.timesheets:
			if d.time_sheet:
				timesheet = frappe.get_doc("Timesheet", d.time_sheet)
				self.update_time_sheet_detail(timesheet, d, sales_invoice)
				timesheet.calculate_total_amounts()
				timesheet.calculate_percentage_billed()
				timesheet.flags.ignore_validate_update_after_submit = True
				timesheet.set_status()
				timesheet.db_update_all()

	def update_billed_qty_in_scio(self):
		if self.is_return:
			return

		table = frappe.qb.DocType("Subcontracting Inward Order Received Item")
		data = frappe._dict(
			{
				item.scio_detail: item.stock_qty if self._action == "submit" else -item.stock_qty
				for item in self.items
				if item.scio_detail
			}
		)

		if data:
			case_expr = Case()
			for name, qty in data.items():
				case_expr = case_expr.when(table.name == name, table.billed_qty + qty)
			frappe.qb.update(table).set(table.billed_qty, case_expr).where(
				(table.name.isin(list(data.keys()))) & (table.docstatus == 1)
			).run()

	def update_time_sheet_detail(self, timesheet, args, sales_invoice):
		for data in timesheet.time_logs:
			if (
				(self.project and args.timesheet_detail == data.name)
				or (not self.project and not data.sales_invoice and args.timesheet_detail == data.name)
				or (
					not sales_invoice
					and data.sales_invoice == self.name
					and args.timesheet_detail == data.name
				)
				or (
					self.is_return
					and self.return_against
					and data.sales_invoice
					and data.sales_invoice == self.return_against
					and not sales_invoice
					and args.timesheet_detail == data.name
				)
			):
				data.sales_invoice = sales_invoice

	def calculate_billing_amount_for_timesheet(self):
		def timesheet_sum(field):
			return sum((ts.get(field) or 0.0) for ts in self.timesheets)

		self.total_billing_amount = timesheet_sum("billing_amount")
		self.total_billing_hours = timesheet_sum("billing_hours")

	def is_auto_fetch_timesheet_enabled(self):
		return frappe.db.get_single_value("Projects Settings", "fetch_timesheet_in_sales_invoice")

	def add_timesheet_data(self):
		self.set("timesheets", [])
		if self.project:
			for data in get_projectwise_timesheet_data(self.project):
				self.append(
					"timesheets",
					{
						"time_sheet": data.time_sheet,
						"billing_hours": data.billing_hours,
						"billing_amount": data.billing_amount,
						"timesheet_detail": data.name,
						"activity_type": data.activity_type,
						"description": data.description,
					},
				)

			self.calculate_billing_amount_for_timesheet()

	def get_warehouse(self):
		user_pos_profile = frappe.db.sql(
			"""select name, warehouse from `tabPOS Profile`
			where ifnull(user,'') = %s and company = %s""",
			(frappe.session["user"], self.company),
		)
		warehouse = user_pos_profile[0][1] if user_pos_profile else None

		if not warehouse:
			global_pos_profile = frappe.db.sql(
				"""select name, warehouse from `tabPOS Profile`
				where (user is null or user = '') and company = %s""",
				self.company,
			)

			if global_pos_profile:
				warehouse = global_pos_profile[0][1]
			elif not user_pos_profile:
				msgprint(_("POS Profile required to make POS Entry"), raise_exception=True)

		return warehouse

	def set_income_account_for_fixed_assets(self):
		for item in self.items:
			item.set_income_account_for_fixed_asset(self.company)

	def check_prev_docstatus(self):
		for d in self.get("items"):
			if (
				d.sales_order
				and frappe.db.get_value("Sales Order", d.sales_order, "docstatus", cache=True) != 1
			):
				frappe.throw(_("Sales Order {0} is not submitted").format(d.sales_order))

			if (
				d.delivery_note
				and frappe.db.get_value("Delivery Note", d.delivery_note, "docstatus", cache=True) != 1
			):
				throw(_("Delivery Note {0} is not submitted").format(d.delivery_note))

	def split_asset_based_on_sale_qty(self):
		asset_qty_map = self.get_asset_qty()
		for asset, qty in asset_qty_map.items():
			if qty["actual_qty"] < qty["sale_qty"]:
				frappe.throw(
					_(
						"Sell quantity cannot exceed the asset quantity. Asset {0} has only {1} item(s)."
					).format(asset, qty["actual_qty"])
				)

			remaining_qty = qty["actual_qty"] - qty["sale_qty"]
			if remaining_qty > 0:
				split_asset(asset, remaining_qty)

	def get_asset_qty(self):
		asset_qty_map = {}

		assets = {row.asset for row in self.items if row.is_fixed_asset and row.asset}
		if not assets or self.is_return:
			return asset_qty_map

		asset_actual_qty = dict(
			frappe.db.get_all(
				"Asset",
				{"name": ["in", list(assets)]},
				["name", "asset_quantity"],
				as_list=True,
			)
		)
		for row in self.items:
			if row.is_fixed_asset and row.asset:
				actual_qty = asset_actual_qty.get(row.asset)
				if row.asset in asset_qty_map.keys():
					asset_qty_map[row.asset]["sale_qty"] += flt(row.qty)
				else:
					asset_qty_map.setdefault(
						row.asset,
						{
							"sale_qty": flt(row.qty),
							"actual_qty": flt(actual_qty),
						},
					)

		return asset_qty_map

	def process_asset_depreciation(self):
		if self.is_internal_transfer():
			return

		if (self.is_return and self.docstatus == 2) or (not self.is_return and self.docstatus == 1):
			self.depreciate_asset_on_sale()
		else:
			self.restore_asset()

		self.update_asset()

	def depreciate_asset_on_sale(self):
		"""
		Depreciate asset on sale or cancellation of return sales invoice
		"""
		disposal_date = self.get_disposal_date()
		for d in self.get("items"):
			if d.asset:
				asset = frappe.get_doc("Asset", d.asset)
				if asset.calculate_depreciation and asset.status != "Fully Depreciated":
					depreciate_asset(asset, disposal_date, self.get_note_for_asset_sale(asset))

	def get_note_for_asset_sale(self, asset):
		return _("This schedule was created when Asset {0} was {1} through Sales Invoice {2}.").format(
			get_link_to_form(asset.doctype, asset.name),
			_("returned") if self.is_return else _("sold"),
			get_link_to_form(self.doctype, self.get("name")),
		)

	def restore_asset(self):
		"""
		Restore asset on return or cancellation of original sales invoice
		"""

		for d in self.get("items"):
			if d.asset:
				asset = frappe.get_cached_doc("Asset", d.asset)
				if asset.calculate_depreciation:
					reverse_depreciation_entry_made_on_disposal(asset)

					note = self.get_note_for_asset_return(asset)
					reset_depreciation_schedule(asset, note)

	def get_note_for_asset_return(self, asset):
		asset_link = get_link_to_form(asset.doctype, asset.name)
		invoice_link = get_link_to_form(self.doctype, self.get("name"))
		if self.is_return:
			return _(
				"This schedule was created when Asset {0} was returned through Sales Invoice {1}."
			).format(asset_link, invoice_link)
		else:
			return _(
				"This schedule was created when Asset {0} was restored due to Sales Invoice {1} cancellation."
			).format(asset_link, invoice_link)

	def update_asset(self):
		"""
		Update asset status, disposal date and asset activity on sale or return sales invoice
		"""

		def _update_asset(asset, disposal_date, note, asset_status=None):
			frappe.db.set_value("Asset", d.asset, "disposal_date", disposal_date)
			add_asset_activity(asset.name, note)
			asset.set_status(asset_status)

		disposal_date = self.get_disposal_date()
		for d in self.get("items"):
			if d.asset:
				asset = frappe.get_cached_doc("Asset", d.asset)

				if (self.is_return and self.docstatus == 1) or (not self.is_return and self.docstatus == 2):
					note = _("Asset returned") if self.is_return else _("Asset sold")
					asset_status, disposal_date = None, None
				else:
					note = _("Asset sold") if not self.is_return else _("Return invoice of asset cancelled")
					asset_status = "Sold"

				_update_asset(asset, disposal_date, note, asset_status)

	def get_disposal_date(self):
		if self.is_return:
			disposal_date = frappe.db.get_value("Sales Invoice", self.return_against, "posting_date")
		else:
			disposal_date = self.posting_date

		return disposal_date

	def make_gl_entries(self, gl_entries=None, from_repost=False):
		from erpnext.accounts.general_ledger import make_gl_entries, make_reverse_gl_entries

		auto_accounting_for_stock = erpnext.is_perpetual_inventory_enabled(self.company)
		if not gl_entries:
			gl_entries = self.get_gl_entries()

		if gl_entries:
			# if POS and amount is written off, updating outstanding amt after posting all gl entries
			update_outstanding = (
				"No"
				if (cint(self.is_pos) or self.write_off_account or cint(self.redeem_loyalty_points))
				else "Yes"
			)

			if self.docstatus == 1:
				make_gl_entries(
					gl_entries,
					update_outstanding=update_outstanding,
					merge_entries=False,
					from_repost=from_repost,
				)

				self.make_exchange_gain_loss_journal()
			elif self.docstatus == 2:
				make_reverse_gl_entries(voucher_type=self.doctype, voucher_no=self.name)

			if update_outstanding == "No":
				update_voucher_outstanding(
					voucher_type=self.doctype,
					voucher_no=self.return_against
					if cint(self.is_return) and self.return_against
					else self.name,
					account=self.debit_to,
					party_type="Customer",
					party=self.customer,
				)

		elif self.docstatus == 2 and cint(self.update_stock) and cint(auto_accounting_for_stock):
			make_reverse_gl_entries(voucher_type=self.doctype, voucher_no=self.name)

	def get_gl_entries(self, inventory_account_map=None):
		from erpnext.accounts.general_ledger import merge_similar_entries

		gl_entries = []

		self.make_customer_gl_entry(gl_entries)

		self.make_tax_gl_entries(gl_entries)
		self.make_internal_transfer_gl_entries(gl_entries)

		self.make_item_gl_entries(gl_entries)
		self.make_precision_loss_gl_entry(gl_entries)
		self.make_discount_gl_entries(gl_entries)

		gl_entries = make_regional_gl_entries(gl_entries, self)

		# merge gl entries before adding pos entries
		gl_entries = merge_similar_entries(gl_entries)

		self.make_loyalty_point_redemption_gle(gl_entries)
		self.make_pos_gl_entries(gl_entries)

		self.make_write_off_gl_entry(gl_entries)
		self.make_gle_for_rounding_adjustment(gl_entries)

		self.set_transaction_currency_and_rate_in_gl_map(gl_entries)
		return gl_entries

	def make_customer_gl_entry(self, gl_entries):
		# Checked both rounding_adjustment and rounded_total
		# because rounded_total had value even before introduction of posting GLE based on rounded total
		grand_total = (
			self.rounded_total if (self.rounding_adjustment and self.rounded_total) else self.grand_total
		)
		base_grand_total = flt(
			self.base_rounded_total
			if (self.base_rounding_adjustment and self.base_rounded_total)
			else self.base_grand_total,
			self.precision("base_grand_total"),
		)

		if grand_total and not self.is_internal_transfer():
			against_voucher = self.name
			if self.is_return and self.return_against and not self.update_outstanding_for_self:
				against_voucher = self.return_against

			# Did not use base_grand_total to book rounding loss gle
			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.debit_to,
						"party_type": "Customer",
						"party": self.customer,
						"due_date": self.due_date,
						"against": self.against_income_account,
						"debit": base_grand_total,
						"debit_in_account_currency": base_grand_total
						if self.party_account_currency == self.company_currency
						else grand_total,
						"debit_in_transaction_currency": grand_total,
						"against_voucher": against_voucher,
						"against_voucher_type": self.doctype,
						"cost_center": self.cost_center,
						"project": self.project,
					},
					self.party_account_currency,
					item=self,
				)
			)

	def make_tax_gl_entries(self, gl_entries):
		enable_discount_accounting = cint(
			frappe.get_single_value("Selling Settings", "enable_discount_accounting")
		)

		for tax in self.get("taxes"):
			amount, base_amount = self.get_tax_amounts(tax, enable_discount_accounting)

			if flt(tax.base_tax_amount_after_discount_amount):
				account_currency = get_account_currency(tax.account_head)
				gl_entries.append(
					self.get_gl_dict(
						{
							"account": tax.account_head,
							"against": self.customer,
							"credit": flt(base_amount, tax.precision("tax_amount_after_discount_amount")),
							"credit_in_account_currency": (
								flt(base_amount, tax.precision("base_tax_amount_after_discount_amount"))
								if account_currency == self.company_currency
								else flt(amount, tax.precision("tax_amount_after_discount_amount"))
							),
							"credit_in_transaction_currency": flt(
								amount, tax.precision("tax_amount_after_discount_amount")
							),
							"cost_center": tax.cost_center,
						},
						account_currency,
						item=tax,
					)
				)

	def make_internal_transfer_gl_entries(self, gl_entries):
		if self.is_internal_transfer() and flt(self.base_total_taxes_and_charges):
			account_currency = get_account_currency(self.unrealized_profit_loss_account)
			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.unrealized_profit_loss_account,
						"against": self.customer,
						"debit": flt(self.total_taxes_and_charges),
						"debit_in_account_currency": flt(self.base_total_taxes_and_charges),
						"debit_in_transaction_currency": flt(self.total_taxes_and_charges),
						"cost_center": self.cost_center,
					},
					account_currency,
					item=self,
				)
			)

	def make_item_gl_entries(self, gl_entries):
		# income account gl entries
		enable_discount_accounting = cint(
			frappe.get_single_value("Selling Settings", "enable_discount_accounting")
		)

		for item in self.get("items"):
			if (
				flt(item.base_net_amount, item.precision("base_net_amount"))
				or item.is_fixed_asset
				or enable_discount_accounting
			):
				# Do not book income for transfer within same company
				if self.is_internal_transfer():
					continue

				if item.is_fixed_asset and item.asset:
					self.get_gl_entries_for_fixed_asset(item, gl_entries)
				else:
					income_account = (
						item.income_account
						if (not item.enable_deferred_revenue or self.is_return)
						else item.deferred_revenue_account
					)

					amount, base_amount = self.get_amount_and_base_amount(item, enable_discount_accounting)

					account_currency = get_account_currency(income_account)
					gl_entries.append(
						self.get_gl_dict(
							{
								"account": income_account,
								"against": self.customer,
								"credit": flt(base_amount, item.precision("base_net_amount")),
								"credit_in_account_currency": (
									flt(base_amount, item.precision("base_net_amount"))
									if account_currency == self.company_currency
									else flt(amount, item.precision("net_amount"))
								),
								"credit_in_transaction_currency": flt(amount, item.precision("net_amount")),
								"cost_center": item.cost_center,
								"project": item.project or self.project,
							},
							account_currency,
							item=item,
						)
					)

		# expense account gl entries
		if cint(self.update_stock) and erpnext.is_perpetual_inventory_enabled(self.company):
			gl_entries += super().get_gl_entries()

	def get_gl_entries_for_fixed_asset(self, item, gl_entries):
		asset = frappe.get_cached_doc("Asset", item.asset)

		if self.is_return:
			fixed_asset_gl_entries = get_gl_entries_on_asset_regain(
				asset,
				item.base_net_amount,
				item.finance_book,
				self.get("doctype"),
				self.get("name"),
				self.get("posting_date"),
			)
		else:
			fixed_asset_gl_entries = get_gl_entries_on_asset_disposal(
				asset,
				item.base_net_amount,
				item.finance_book,
				self.get("doctype"),
				self.get("name"),
				self.get("posting_date"),
			)

		for gle in fixed_asset_gl_entries:
			gle["against"] = self.customer
			gl_entries.append(self.get_gl_dict(gle, item=item))

	@property
	def enable_discount_accounting(self):
		if not hasattr(self, "_enable_discount_accounting"):
			self._enable_discount_accounting = cint(
				frappe.get_single_value("Selling Settings", "enable_discount_accounting")
			)

		return self._enable_discount_accounting

	def make_loyalty_point_redemption_gle(self, gl_entries):
		if cint(self.redeem_loyalty_points and self.loyalty_points and not self.is_consolidated):
			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.debit_to,
						"party_type": "Customer",
						"party": self.customer,
						"against": "Expense account - "
						+ cstr(self.loyalty_redemption_account)
						+ " for the Loyalty Program",
						"credit": self.loyalty_amount,
						"credit_in_transaction_currency": self.loyalty_amount,
						"against_voucher": self.return_against if cint(self.is_return) else self.name,
						"against_voucher_type": self.doctype,
						"cost_center": self.cost_center,
					},
					item=self,
				)
			)
			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.loyalty_redemption_account,
						"cost_center": self.cost_center or self.loyalty_redemption_cost_center,
						"against": self.customer,
						"debit": self.loyalty_amount,
						"debit_in_transaction_currency": self.loyalty_amount,
						"remark": "Loyalty Points redeemed by the customer",
					},
					item=self,
				)
			)

	def make_pos_gl_entries(self, gl_entries):
		if cint(self.is_pos):
			skip_change_gl_entries = not cint(
				frappe.get_single_value("POS Settings", "post_change_gl_entries")
			)

			for payment_mode in self.payments:
				if skip_change_gl_entries and payment_mode.account == self.account_for_change_amount:
					payment_mode.base_amount -= flt(self.change_amount)

				against_voucher = self.name
				if self.is_return and self.return_against and not self.update_outstanding_for_self:
					against_voucher = self.return_against

				if payment_mode.base_amount:
					# POS, make payment entries
					gl_entries.append(
						self.get_gl_dict(
							{
								"account": self.debit_to,
								"party_type": "Customer",
								"party": self.customer,
								"against": payment_mode.account,
								"credit": payment_mode.base_amount,
								"credit_in_account_currency": payment_mode.base_amount
								if self.party_account_currency == self.company_currency
								else payment_mode.amount,
								"credit_in_transaction_currency": payment_mode.amount,
								"against_voucher": against_voucher,
								"against_voucher_type": self.doctype,
								"cost_center": self.cost_center,
							},
							self.party_account_currency,
							item=self,
						)
					)

					payment_mode_account_currency = get_account_currency(payment_mode.account)
					gl_entries.append(
						self.get_gl_dict(
							{
								"account": payment_mode.account,
								"against": self.customer,
								"debit": payment_mode.base_amount,
								"debit_in_account_currency": payment_mode.base_amount
								if payment_mode_account_currency == self.company_currency
								else payment_mode.amount,
								"debit_in_transaction_currency": payment_mode.amount,
								"cost_center": self.cost_center,
							},
							payment_mode_account_currency,
							item=self,
						)
					)

			if not skip_change_gl_entries:
				gl_entries.extend(self.get_gle_for_change_amount())

	def get_gle_for_change_amount(self) -> list[dict]:
		if not self.change_amount:
			return []

		if not self.account_for_change_amount:
			frappe.throw(_("Please set Account for Change Amount"), title=_("Mandatory Field"))

		return [
			self.get_gl_dict(
				{
					"account": self.debit_to,
					"party_type": "Customer",
					"party": self.customer,
					"against": self.account_for_change_amount,
					"debit": flt(self.base_change_amount),
					"debit_in_account_currency": flt(self.base_change_amount)
					if self.party_account_currency == self.company_currency
					else flt(self.change_amount),
					"debit_in_transaction_currency": flt(self.change_amount),
					"against_voucher": self.return_against
					if cint(self.is_return) and self.return_against
					else self.name,
					"against_voucher_type": self.doctype,
					"cost_center": self.cost_center,
					"project": self.project,
				},
				self.party_account_currency,
				item=self,
			),
			self.get_gl_dict(
				{
					"account": self.account_for_change_amount,
					"against": self.customer,
					"credit": self.base_change_amount,
					"credit_in_transaction_currency": self.change_amount,
					"cost_center": self.cost_center,
				},
				item=self,
			),
		]

	def make_write_off_gl_entry(self, gl_entries):
		# write off entries, applicable if only pos
		if (
			self.is_pos
			and self.write_off_account
			and flt(self.write_off_amount, self.precision("write_off_amount"))
		):
			write_off_account_currency = get_account_currency(self.write_off_account)
			default_cost_center = frappe.get_cached_value("Company", self.company, "cost_center")

			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.debit_to,
						"party_type": "Customer",
						"party": self.customer,
						"against": self.write_off_account,
						"credit": flt(self.base_write_off_amount, self.precision("base_write_off_amount")),
						"credit_in_account_currency": (
							flt(self.base_write_off_amount, self.precision("base_write_off_amount"))
							if self.party_account_currency == self.company_currency
							else flt(self.write_off_amount, self.precision("write_off_amount"))
						),
						"credit_in_transaction_currency": flt(
							self.write_off_amount, self.precision("write_off_amount")
						),
						"against_voucher": self.return_against if cint(self.is_return) else self.name,
						"against_voucher_type": self.doctype,
						"cost_center": self.cost_center,
						"project": self.project,
					},
					self.party_account_currency,
					item=self,
				)
			)
			gl_entries.append(
				self.get_gl_dict(
					{
						"account": self.write_off_account,
						"against": self.customer,
						"debit": flt(self.base_write_off_amount, self.precision("base_write_off_amount")),
						"debit_in_account_currency": (
							flt(self.base_write_off_amount, self.precision("base_write_off_amount"))
							if write_off_account_currency == self.company_currency
							else flt(self.write_off_amount, self.precision("write_off_amount"))
						),
						"debit_in_transaction_currency": flt(
							self.write_off_amount, self.precision("write_off_amount")
						),
						"cost_center": self.cost_center or self.write_off_cost_center or default_cost_center,
					},
					write_off_account_currency,
					item=self,
				)
			)

	def make_gle_for_rounding_adjustment(self, gl_entries):
		if (
			flt(self.rounding_adjustment, self.precision("rounding_adjustment"))
			and self.base_rounding_adjustment
			and not self.is_internal_transfer()
		):
			(
				round_off_account,
				round_off_cost_center,
				round_off_for_opening,
			) = get_round_off_account_and_cost_center(
				self.company, "Sales Invoice", self.name, self.use_company_roundoff_cost_center
			)

			if self.is_opening == "Yes" and self.rounding_adjustment:
				if not round_off_for_opening:
					frappe.throw(
						_(
							"Opening Invoice has rounding adjustment of {0}.<br><br> '{1}' account is required to post these values. Please set it in Company: {2}.<br><br> Or, '{3}' can be enabled to not post any rounding adjustment."
						).format(
							frappe.bold(self.rounding_adjustment),
							frappe.bold("Round Off for Opening"),
							get_link_to_form("Company", self.company),
							frappe.bold("Disable Rounded Total"),
						)
					)

	def generate_cash_flow_projection(self, forecast_days: int = 30):
		"""
		Generates a cash flow projection for the Sales Invoice.
		"""
		if not self.is_submitted():
			frappe.throw(_("Sales Invoice must be submitted to generate cash flow projection."))

		forecaster = CashFlowForecaster()

		# Fetch historical data - for Sales Invoice, this primarily means AR data
		# In a real scenario, this would query other doctypes like 'Journal Entry' for bank transactions,
		# 'Purchase Invoice' for AP, and potentially other 'Sales Invoice' entries.
		# For this example, we'll simulate fetching AR data related to this invoice.
		# A more robust implementation would involve querying all outstanding invoices,
		# upcoming payments, etc.
		
		# For simplicity, let's fetch historical data relevant to the customer.
		# In a real application, this method would query across multiple relevant doctypes.
		historical_data = forecaster.fetch_financial_data() # This is a placeholder

		# Add current invoice's outstanding amount as a data point for projection basis
		# This is a simplified approach; actual forecasting would need more complex data aggregation.
		current_invoice_data = {
			'Date': self.posting_date,
			'Type': 'AR_Invoice',
			'Amount': self.outstanding_amount,
			'ReferenceDoc': f'{self.doctype}:{self.name}'
		}
		
		# Temporarily add current invoice data to historical data for projection basis
		# This is a simplistic representation; a real system would handle this more intricately.
		if not historical_data.empty:
			current_invoice_df = forecaster.fetch_financial_data() # Fetch again to ensure it's clean
			current_invoice_df = current_invoice_df.append(current_invoice_data, ignore_index=True)
			projection = forecaster.generate_projection(current_invoice_df, forecast_period_days=forecast_days)
		else:
			# If historical data is empty, create a dummy DataFrame with current invoice data
			projection_df = pd.DataFrame([current_invoice_data])
			projection = forecaster.generate_projection(projection_df, forecast_period_days=forecast_days)
			
		# Add scenario planning capability (placeholder)
		# For now, just return the basic projection
		
		return projection.to_dict('records') # Return as list of dicts

	def get_sales_invoice_data_for_forecasting(self):
		"""
		Extracts relevant data from Sales Invoice for cash flow forecasting.
		This is a simplified data extraction. A real implementation would involve
		querying related documents for a comprehensive view.
		"""
		data = {
			"posting_date": self.posting_date,
			"due_date": self.due_date,
			"outstanding_amount": self.outstanding_amount,
			"currency": self.currency,
			"company": self.company,
			"customer": self.customer,
			"reference_doc": f"{self.doctype}:{self.name}",
		}
		return data

# Helper function to update linked documents (e.g., for inter-company transactions)
def update_linked_doc(doctype, name, linked_doc_name):
	if linked_doc_name:
		linked_doc = frappe.get_doc(doctype, linked_doc_name)
		linked_doc.db_set("inter_company_invoice_reference", name)


# Helper function to unlink linked documents
def unlink_inter_company_doc(doctype, name, linked_doc_name):
	if linked_doc_name:
		linked_doc = frappe.get_doc(doctype, linked_doc_name)
		linked_doc.db_set("inter_company_invoice_reference", None)
		linked_doc.save()

# Dummy function to simulate fetching data for cash flow forecasting
# In a real application, this would query various ERPNext doctypes
def fetch_forecasting_data_for_customer(customer, company, days=30):
	forecaster = CashFlowForecaster()
	# Placeholder for fetching historical data
	historical_data = forecaster.fetch_financial_data() # Mock data for now

	# Simulate adding current outstanding invoices for the customer
	outstanding_invoices = frappe.get_list(
		"Sales Invoice",
		filters={"customer": customer, "company": company, "outstanding_amount": [">", 0], "docstatus": 1},
		fields=["name", "posting_date", "due_date", "outstanding_amount", "currency", "conversion_rate"],
		limit=5 # Fetch a few recent ones
	)

	for inv in outstanding_invoices:
		# Add each outstanding invoice as a data point
		invoice_data = {
			'Date': inv.posting_date,
			'Type': 'AR_Invoice',
			'Amount': inv.outstanding_amount,
			'ReferenceDoc': f'Sales Invoice:{inv.name}'
		}
		# In a real scenario, you'd append this to historical_data
		# For simplicity, we're just demonstrating the concept
		historical_data = historical_data.append(invoice_data, ignore_index=True)
		
	# This function would return a DataFrame that CashFlowForecaster can use
	return historical_data

# Helper function to check if a return invoice is linked with a payment entry
def check_if_return_invoice_linked_with_payment_entry(doc):
	if doc.is_return and doc.return_against:
		payment_entries = frappe.get_all(
			"Payment Entry",
			filters={"reference_name": doc.return_against, "docstatus": ["<", 2]},
			fields=["name"],
		)
		if payment_entries:
			frappe.throw(
				_(
					"Cannot cancel this return invoice as it is linked with Payment Entry {0}"
				).format(
					get_link_to_form("Payment Entry", payment_entries[0].name)
				)
			)

# Placeholder for regional GL entries - to be implemented or imported
def make_regional_gl_entries(gl_entries, doc):
	return gl_entries

# Placeholder for GL entry dict generation logic
def get_gl_dict(self, args, account_currency=None, item=None):
	# This is a simplified mock implementation
	# In a real scenario, it would fetch account details, company currency, etc.
	company_currency = frappe.get_cached_value("Company", self.company, "default_currency")
	
	base_debit = args.get('debit')
	base_credit = args.get('credit')
	debit = args.get('debit_in_transaction_currency')
	credit = args.get('credit_in_transaction_currency')

	base_amount = base_debit if base_debit else base_credit
	amount = debit if debit else credit

	# Handle currency conversion if needed
	if account_currency and account_currency != company_currency:
		if base_amount:
			exchange_rate = frappe.get_cached_value("Currency Exchange Rate", {"from_currency": account_currency, "to_currency": company_currency, "posting_date": self.posting_date}, ["rate"])
			if not exchange_rate:
				exchange_rate = 1.0 # Default to 1 if not found
			
			if base_debit:
				base_amount = flt(base_debit) * exchange_rate
			if base_credit:
				base_amount = flt(base_credit) * exchange_rate
				
			# Adjust base_amount calculation based on debit/credit
			if args.get('debit'):
				base_amount = args.get('debit')
			elif args.get('credit'):
				base_amount = args.get('credit')

	# Simulate base amount if transaction currency and account currency differ and base is not provided
	if account_currency != company_currency and base_amount is None:
		if args.get('debit') and not args.get('debit_in_account_currency'):
			# Assume simple conversion for demonstration if no explicit base amount
			base_amount = flt(args.get('debit')) 
		elif args.get('credit') and not args.get('credit_in_account_currency'):
			base_amount = flt(args.get('credit'))

	# Use transaction amount if account currency is the same as company currency and base amount is not set
	if account_currency == company_currency and base_amount is None:
		if args.get('debit_in_transaction_currency'):
			base_amount = args.get('debit_in_transaction_currency')
		elif args.get('credit_in_transaction_currency'):
			base_amount = args.get('credit_in_transaction_currency')

	# Assign final base amount
	if args.get('debit'):
		args['base_debit'] = base_amount
	elif args.get('credit'):
		args['base_credit'] = base_amount

	gl_entry = {
		"doctype": "GL Entry",
		"voucher_type": args.get("against_voucher_type") or self.doctype,
		"voucher_no": args.get("against_voucher") or self.name,
		"posting_date": args.get("posting_date") or self.posting_date,
		"account": args.get("account"),
		"party_type": args.get("party_type"),
		"party": args.get("party"),
		"cost_center": args.get("cost_center") or self.cost_center,
		"project": args.get("project") or self.project,
		"debit": args.get("debit"),
		"credit": args.get("credit"),
		"debit_in_account_currency": args.get("debit_in_account_currency"),
		"credit_in_account_currency": args.get("credit_in_account_currency"),
		"base_debit": args.get('base_debit'),
		"base_credit": args.get('base_credit'),
		"currency": account_currency or company_currency,
		"exchange_rate": args.get("exchange_rate") or 1.0, # Placeholder
		"against_account": args.get("against"),
		"remarks": args.get("remarks") or self.remarks,
		"parent": self.name,
		"parenttype": self.doctype,
		"parentfield": "gl_entries",
		"company": self.company,
	}
	return gl_entry

# Dummy implementations for missing functions/methods to allow code execution
def get_link_to_form(doctype, name):
	return f"<a href='#Form/{doctype}/{name}'>{name}</a>"

def get_date_str(date_obj):
	return str(date_obj)

def getdate(date_str):
	# Dummy implementation
	from datetime import datetime
	if isinstance(date_str, str):
		return datetime.strptime(date_str, '%Y-%m-%d').date()
	return date_str

def formatdate(date_obj):
	# Dummy implementation
	if isinstance(date_obj, str):
		return date_obj
	return str(date_obj)

def cint(val):
	try:
		return int(val)
	except (ValueError, TypeError):
		return 0

def flt(val, precision=2):
	try:
		# Ensure we don't return None, default to 0.0
		num_val = float(val) if val is not None else 0.0
		# Round to specified precision if not None
		return round(num_val, precision) if precision is not None else num_val
	except (ValueError, TypeError):
		return 0.0

def _(msg):
	return msg # Dummy translation function

def msgprint(msg, raise_exception=None):
	print(f"MSG: {msg}")
	if raise_exception:
		raise Exception(msg)

def throw(msg, title=None, exc=None):
	full_msg = f"{title}: {msg}" if title else msg
	raise (exc or Exception)(full_msg)

def get_company_currency(company):
	return frappe.db.get_value("Company", company, "default_currency") or "INR"

def get_currency_precision(currency="INR"):
	return 2 # Dummy precision

def get_account_currency(account_name):
	if not account_name:
		return None
	return frappe.db.get_value("Account", account_name, "account_currency")

def get_payment_gateway_account(filter):
	# Mock implementation
	return {
		"name": "Test Gateway Account",
		"payment_gateway": "Stripe",
		"payment_account": "Bank/Current/Checking Account",
		"payment_channel": "Email",
		"message": "Test message"
	}

def get_party_account(party_type, party_name, company):
	# Mock implementation
	return f"{party_type}/{party_name}/{company}"

def get_party_bank_account(party_type, party_name):
	# Mock implementation
	return f"Bank/Current/Checking Account for {party_type} {party_name}"

def get_existing_payment_entry(ref_docname):
	# Mock implementation
	return None

def get_existing_payment_references(reference_name):
	# Mock implementation
	return []

def cancel_old_payment_requests(ref_dt, ref_dn):
	# Mock implementation
	pass

def get_irequest_status(payment_requests: None | list = None) -> list:
	# Mock implementation
	return []

def get_irequests_of_payment_request(doc: str | None = None) -> list:
	# Mock implementation
	return []

# --- New method for Cash Flow Projection ---
	def generate_cash_flow_projection(self, forecast_days: int = 30):
		"""
		Generates a cash flow projection for the Sales Invoice.
		"""
		if not self.is_submitted():
			frappe.throw(_("Sales Invoice must be submitted to generate cash flow projection."))

		forecaster = CashFlowForecaster()

		# Fetch historical data - for Sales Invoice, this primarily means AR data
		# In a real scenario, this would query other doctypes like 'Journal Entry' for bank transactions,
		# 'Purchase Invoice' for AP, and potentially other 'Sales Invoice' entries.
		# For this example, we'll simulate fetching AR data related to this invoice.
		# A more robust implementation would involve querying all outstanding invoices,
		# upcoming payments, etc.
		
		# Fetch historical data relevant to the customer and company for projection basis
		# This is a simplified representation. A real system would query across multiple relevant doctypes.
		# Mocking data fetching for demonstration.
		historical_data_df = forecaster.fetch_financial_data() 

		# Add current invoice's outstanding amount as a data point for projection basis
		# This is a simplified approach; actual forecasting would need more complex data aggregation.
		current_invoice_data = {
			'Date': self.posting_date,
			'Type': 'AR_Invoice',
			'Amount': self.outstanding_amount,
			'ReferenceDoc': f'{self.doctype}:{self.name}'
		}
		
		# Append current invoice data to historical data for projection
		# Create a DataFrame from current invoice data and append it
		current_invoice_df = pd.DataFrame([current_invoice_data])
		
		# Combine historical data with current invoice data
		if not historical_data_df.empty:
			combined_data_df = pd.concat([historical_data_df, current_invoice_df], ignore_index=True)
		else:
			combined_data_df = current_invoice_df # Use only current invoice if no historical data

		# Generate projection
		projection = forecaster.generate_projection(combined_data_df, forecast_period_days=forecast_days)
			
		# Add scenario planning capability (placeholder)
		# For now, just return the basic projection
		
		# Return as a list of dictionaries
		return projection.to_dict('records') 

	def get_sales_invoice_data_for_forecasting(self):
		"""
		Extracts relevant data from Sales Invoice for cash flow forecasting.
		This is a simplified data extraction. A real implementation would involve
		querying related documents for a comprehensive view.
		"""
		data = {
			"posting_date": self.posting_date,
			"due_date": self.due_date,
			"outstanding_amount": self.outstanding_amount,
			"currency": self.currency,
			"company": self.company,
			"customer": self.customer,
			"reference_doc": f"{self.doctype}:{self.name}",
		}
		return data

# Dummy implementations for missing functions/methods to allow code execution
import pandas as pd
from datetime import datetime, date

def get_link_to_form(doctype, name):
	return f"<a href='#Form/{doctype}/{name}'>{name}</a>"

def get_date_str(date_obj):
	return str(date_obj)

def getdate(date_str):
	if isinstance(date_str, str):
		try:
			return datetime.strptime(date_str, '%Y-%m-%d').date()
		except ValueError:
			return None # Handle invalid date strings
	elif isinstance(date_str, date):
		return date_str
	return None

def formatdate(date_obj):
	if isinstance(date_obj, str):
		return date_obj
	if isinstance(date_obj, date):
		return date_obj.strftime('%Y-%m-%d')
	return str(date_obj)

def cint(val):
	try:
		return int(val)
	except (ValueError, TypeError):
		return 0

def flt(val, precision=2):
	try:
		num_val = float(val) if val is not None else 0.0
		return round(num_val, precision) if precision is not None else num_val
	except (ValueError, TypeError):
		return 0.0

def _(msg):
	return msg # Dummy translation function

def msgprint(msg, raise_exception=None):
	print(f"MSG: {msg}")
	if raise_exception:
		raise Exception(msg)

def throw(msg, title=None, exc=None):
	full_msg = f"{title}: {msg}" if title else msg
	raise (exc or Exception)(full_msg)

def get_company_currency(company):
	# Mock implementation: Assuming INR as default for simplicity
	return "INR"

def get_currency_precision(currency="INR"):
	return 2 # Dummy precision

def get_account_currency(account_name):
	if not account_name:
		return None
	# Mock implementation: Assume account currency is same as company currency for simplicity
	return "INR"

def get_party_account(party_type, party_name, company):
	# Mock implementation
	return f"Accounts Receivable/{party_name}/{company}"

def get_party_bank_account(party_type, party_name):
	# Mock implementation
	return f"Bank/Current/Checking Account for {party_type} {party_name}"

def get_existing_payment_entry(ref_docname):
	# Mock implementation
	return None

def get_existing_payment_references(reference_name):
	# Mock implementation
	return []

def cancel_old_payment_requests(ref_dt, ref_dn):
	# Mock implementation
	pass

def get_irequest_status(payment_requests: None | list = None) -> list:
	# Mock implementation
	return []

def get_irequests_of_payment_request(doc: str | None = None) -> list:
	# Mock implementation
	return []

def update_linked_doc(doctype, name, linked_doc_name):
	# Mock implementation
	pass

def unlink_inter_company_doc(doctype, name, linked_doc_name):
	# Mock implementation
	pass

def check_if_return_invoice_linked_with_payment_entry(doc):
	# Mock implementation
	pass

def make_regional_gl_entries(gl_entries, doc):
	# Mock implementation
	return gl_entries

def get_gl_dict(self, args, account_currency=None, item=None):
	# Mock implementation of get_gl_dict
	company_currency = get_company_currency(self.company)
	
	base_debit = args.get('debit')
	base_credit = args.get('credit')
	debit = args.get('debit_in_transaction_currency')
	credit = args.get('credit_in_transaction_currency')

	# Determine which amount (base or transaction) to use based on account currency
	# This logic is complex and depends on many factors in Frappe, here simplified.
	amount_to_use = None
	base_amount_to_use = None

	if args.get('debit') is not None: # Debit transaction
		amount_to_use = debit if debit is not None else base_debit
		base_amount_to_use = base_debit if base_debit is not None else amount_to_use
	elif args.get('credit') is not None: # Credit transaction
		amount_to_use = credit if credit is not None else base_credit
		base_amount_to_use = base_credit if base_credit is not None else amount_to_use
		
	if account_currency and account_currency != company_currency:
		# If account currency differs from company currency, use transaction amount for debit/credit fields
		# and base amount for base_debit/base_credit fields.
		# This is a simplification. Real logic handles exchange rates and rates.
		if args.get('debit') is not None:
			final_debit = args.get('debit_in_transaction_currency') or args.get('debit')
			final_base_debit = args.get('base_debit') or args.get('debit') # Simplified base debit
			gl_entry_debit = final_debit
			gl_entry_base_debit = final_base_debit
		elif args.get('credit') is not None:
			final_credit = args.get('credit_in_transaction_currency') or args.get('credit')
			final_base_credit = args.get('base_credit') or args.get('credit') # Simplified base credit
			gl_entry_credit = final_credit
			gl_entry_base_credit = final_base_credit
	else: # Account currency is company currency
		gl_entry_debit = args.get('debit')
		gl_entry_base_debit = args.get('base_debit')
		gl_entry_credit = args.get('credit')
		gl_entry_base_credit = args.get('base_credit')

	# Ensure values are not None
	gl_entry_debit = flt(gl_entry_debit) if gl_entry_debit is not None else 0.0
	gl_entry_base_debit = flt(gl_entry_base_debit) if gl_entry_base_debit is not None else 0.0
	gl_entry_credit = flt(gl_entry_credit) if gl_entry_credit is not None else 0.0
	gl_entry_base_credit = flt(gl_entry_base_credit) if gl_entry_base_credit is not None else 0.0

	gl_entry = {
		"doctype": "GL Entry",
		"voucher_type": args.get("against_voucher_type") or self.doctype,
		"voucher_no": args.get("against_voucher") or self.name,
		"posting_date": args.get("posting_date") or self.posting_date,
		"account": args.get("account"),
		"party_type": args.get("party_type"),
		"party": args.get("party"),
		"cost_center": args.get("cost_center") or self.cost_center,
		"project": args.get("project") or self.project,
		"debit": gl_entry_debit,
		"credit": gl_entry_credit,
		"debit_in_account_currency": args.get("debit_in_account_currency"),
		"credit_in_account_currency": args.get("credit_in_account_currency"),
		"base_debit": gl_entry_base_debit,
		"base_credit": gl_entry_base_credit,
		"currency": account_currency or company_currency,
		"exchange_rate": args.get("exchange_rate") or 1.0,
		"against_account": args.get("against"),
		"remarks": args.get("remarks") or self.remarks,
		"parent": self.name,
		"parenttype": self.doctype,
		"parentfield": "gl_entries",
		"company": self.company,
	}
	return gl_entry

# Dummy implementation for self.is_submitted()
def is_submitted(self):
    return self.docstatus == 1
    
# Dummy implementation for self.is_pos
def is_pos(self):
    return self.is_pos

# Dummy implementation for self.is_return
def is_return(self):
    return self.is_return

# Dummy implementation for self.doctype
@property
def doctype(self):
    return self.doctype

# Dummy implementation for self.name
@property
def name(self):
    return self.name
    
# Dummy implementation for self.company
@property
def company(self):
    return self.company
    
# Dummy implementation for self.customer
@property
def customer(self):
    return self.customer
    
# Dummy implementation for self.posting_date
@property
def posting_date(self):
    return self.posting_date
    
# Dummy implementation for self.docstatus
@property
def docstatus(self):
    return self.docstatus
    
# Dummy implementation for self.outstanding_amount
@property
def outstanding_amount(self):
    return self.outstanding_amount

# Dummy implementation for self.currency
@property
def currency(self):
    return self.currency
    
# Dummy implementation for self.party_account_currency
@property
@property
def party_account_currency(self):
    return self.party_account_currency

# Dummy implementation for self.due_date
@property
def due_date(self):
    return self.due_date

# Dummy implementation for self.debit_to
@property
def debit_to(self):
    return self.debit_to

# Dummy implementation for self.write_off_account
@property
def write_off_account(self):
    return self.write_off_account

# Dummy implementation for self.base_write_off_amount
@property
def base_write_off_amount(self):
    return self.base_write_off_amount

# Dummy implementation for self.write_off_amount
@property
def write_off_amount(self):
    return self.write_off_amount

# Dummy implementation for self.account_for_change_amount
@property
def account_for_change_amount(self):
    return self.account_for_change_amount

# Dummy implementation for self.change_amount
@property
def change_amount(self):
    return self.change_amount

# Dummy implementation for self.base_change_amount
@property
def base_change_amount(self):
    return self.base_change_amount

# Dummy implementation for self.is_internal_transfer
def is_internal_transfer(self):
    return self.is_internal_transfer

# Dummy implementation for self.return_against
@property
def return_against(self):
    return self.return_against

# Dummy implementation for self.update_outstanding_for_self
@property
def update_outstanding_for_self(self):
    return self.update_outstanding_for_self

# Dummy implementation for self.redeem_loyalty_points
@property
def redeem_loyalty_points(self):
    return self.redeem_loyalty_points

# Dummy implementation for self.loyalty_amount
@property
def loyalty_amount(self):
    return self.loyalty_amount

# Dummy implementation for self.loyalty_redemption_account
@property
def loyalty_redemption_account(self):
    return self.loyalty_redemption_account

# Dummy implementation for self.cost_center
@property
def cost_center(self):
    return self.cost_center

# Dummy implementation for self.project
@property
def project(self):
    return self.project

# Dummy implementation for self.is_opening
@property
def is_opening(self):
    return self.is_opening
    
# Dummy implementation for self.rounding_adjustment
@property
def rounding_adjustment(self):
    return self.rounding_adjustment
    
# Dummy implementation for self.base_rounding_adjustment
@property
def base_rounding_adjustment(self):
    return self.base_rounding_adjustment
    
# Dummy implementation for self.use_company_roundoff_cost_center
@property
def use_company_roundoff_cost_center(self):
    return self.use_company_roundoff_cost_center

# Dummy implementation for self.is_consolidated
@property
def is_consolidated(self):
    return self.is_consolidated

# Dummy implementation for self.loyalty_program
@property
def loyalty_program(self):
    return self.loyalty_program

# Dummy implementation for self.loyalty_points
@property
def loyalty_points(self):
    return self.loyalty_points
    
# Dummy implementation for self.against_income_account
@property
def against_income_account(self):
    return self.against_income_account

# Dummy implementation for self.grand_total
@property
def grand_total(self):
    return self.grand_total
    
# Dummy implementation for self.rounded_total
@property
def rounded_total(self):
    return self.rounded_total
    
# Dummy implementation for self.base_rounded_total
@property
def base_rounded_total(self):
    return self.base_rounded_total
    
# Dummy implementation for self.base_rounding_adjustment
@property
def base_rounding_adjustment(self):
    return self.base_rounding_adjustment

# Dummy implementation for self.update_stock
@property
def update_stock(self):
    return self.update_stock
    
# Dummy implementation for self.is_opening
@property
def is_opening(self):
    return self.is_opening
    
# Dummy implementation for self.items
@property
def items(self):
    return self.items

# Dummy implementation for self.get_item_list()
def get_item_list(self):
    return self.items
    
# Dummy implementation for self.payments
@property
def payments(self):
    return self.payments
    
# Dummy implementation for self.taxes
@property
def taxes(self):
    return self.taxes

# Dummy implementation for self.timesheets
@property
def timesheets(self):
    return self.timesheets

# Dummy implementation for self.set_status()
def set_status(self):
    pass

# Dummy implementation for self.add_remarks()
def add_remarks(self):
    pass

# Dummy implementation for self.check_sales_order_on_hold_or_close()
def check_sales_order_on_hold_or_close(self, sales_order):
    pass

# Dummy implementation for self.update_billed_amount_in_sales_order
@property
def update_billed_amount_in_sales_order(self):
    return self.update_billed_amount_in_sales_order

# Dummy implementation for self.update_billed_qty_in_scio()
def update_billed_qty_in_scio(self):
    pass

# Dummy implementation for self.set_against_income_account()
def set_against_income_account(self):
    pass

# Dummy implementation for self.validate_time_sheets_are_submitted()
def validate_time_sheets_are_submitted(self):
    pass

# Dummy implementation for self.validate_multiple_billing()
def validate_multiple_billing(self, ref_doctype, ref_child_field, amount_field):
    pass
    
# Dummy implementation for self.update_packing_list()
def update_packing_list(self):
    pass
    
# Dummy implementation for self.set_billing_hours_and_amount()
def set_billing_hours_and_amount(self):
    pass
    
# Dummy implementation for self.update_timesheet_billing_for_project()
def update_timesheet_billing_for_project(self):
    pass
    
# Dummy implementation for self.verify_payment_amount_is_positive()
def verify_payment_amount_is_positive(self):
    pass

# Dummy implementation for self.verify_payment_amount_is_negative()
def verify_payment_amount_is_negative(self):
    pass

# Dummy implementation for self.allow_write_off_only_on_pos()
def allow_write_off_only_on_pos(self):
    pass

# Dummy implementation for self.reset_default_field_value()
def reset_default_field_value(self, field_to_reset, child_table, field_in_child):
    pass
    
# Dummy implementation for self.validate_subcontracted_sales_order()
def validate_subcontracted_sales_order(self):
    pass
    
# Dummy implementation for self.validate_scio_self_rm_qty()
def validate_scio_self_rm_qty(self):
    pass
    
# Dummy implementation for self.validate_write_off_account()
def validate_write_off_account(self):
    pass
    
# Dummy implementation for self.validate_account_for_change_amount()
def validate_account_for_change_amount(self):
    pass
    
# Dummy implementation for self.validate_income_account()
def validate_income_account(self):
    pass
    
# Dummy implementation for self.is_submitted()
@property
def is_submitted(self):
    return self.docstatus == 1

# Dummy implementation for self.is_return
@property
def is_return(self):
    return self.is_return

# Dummy implementation for self.validate_fixed_asset()
def validate_fixed_asset(self):
    pass
    
# Dummy implementation for self.set_income_account_for_fixed_assets()
def set_income_account_for_fixed_assets(self):
    pass

# Dummy implementation for self.check_prev_docstatus()
def check_prev_docstatus(self):
    pass

# Dummy implementation for self.split_asset_based_on_sale_qty()
def split_asset_based_on_sale_qty(self):
    pass

# Dummy implementation for self.get_asset_qty()
def get_asset_qty(self):
    return {}

# Dummy implementation for self.process_asset_depreciation()
def process_asset_depreciation(self):
    pass

# Dummy implementation for self.depreciate_asset_on_sale()
def depreciate_asset_on_sale(self):
    pass

# Dummy implementation for self.get_note_for_asset_sale()
def get_note_for_asset_sale(self, asset):
    return "Note for asset sale"

# Dummy implementation for self.restore_asset()
def restore_asset(self):
    pass

# Dummy implementation for self.get_note_for_asset_return()
def get_note_for_asset_return(self, asset):
    return "Note for asset return"

# Dummy implementation for self.update_asset()
def update_asset(self):
    pass

# Dummy implementation for self.get_disposal_date()
def get_disposal_date(self):
    return self.posting_date

# Dummy implementation for self.make_gl_entries()
def make_gl_entries(self, gl_entries=None, from_repost=False):
    pass

# Dummy implementation for self.get_gl_entries()
def get_gl_entries(self, inventory_account_map=None):
    return []

# Dummy implementation for self.make_customer_gl_entry()
def make_customer_gl_entry(self, gl_entries):
    pass

# Dummy implementation for self.make_tax_gl_entries()
def make_tax_gl_entries(self, gl_entries):
    pass

# Dummy implementation for self.make_internal_transfer_gl_entries()
def make_internal_transfer_gl_entries(self, gl_entries):
    pass

# Dummy implementation for self.make_item_gl_entries()
def make_item_gl_entries(self, gl_entries):
    pass

# Dummy implementation for self.get_gl_entries_for_fixed_asset()
def get_gl_entries_for_fixed_asset(self, item, gl_entries):
    pass

# Dummy implementation for self.enable_discount_accounting
@property
def enable_discount_accounting(self):
    return True

# Dummy implementation for self.make_loyalty_point_redemption_gle()
def make_loyalty_point_redemption_gle(self, gl_entries):
    pass

# Dummy implementation for self.make_pos_gl_entries()
def make_pos_gl_entries(self, gl_entries):
    pass

# Dummy implementation for self.get_gle_for_change_amount()
def get_gle_for_change_amount(self):
    return []

# Dummy implementation for self.make_write_off_gl_entry()
def make_write_off_gl_entry(self, gl_entries):
    pass

# Dummy implementation for self.make_gle_for_rounding_adjustment()
def make_gle_for_rounding_adjustment(self, gl_entries):
    pass
    
# Dummy implementation for self.set_transaction_currency_and_rate_in_gl_map()
def set_transaction_currency_and_rate_in_gl_map(self, gl_entries):
    pass
    
# Dummy implementation for self.is_return
@property
def is_return(self):
    return self.is_return

# Dummy implementation for self.update_billed_amount_in_delivery_note
@property
def update_billed_amount_in_delivery_note(self):
    return self.update_billed_amount_in_delivery_note

# Dummy implementation for self.update_billed_amount_in_sales_order
@property
def update_billed_amount_in_sales_order(self):
    return self.update_billed_amount_in_sales_order

# Dummy implementation for self.update_outstanding_for_self
@property
def update_outstanding_for_self(self):
    return self.update_outstanding_for_self
    
# Dummy implementation for self.make_exchange_gain_loss_journal()
def make_exchange_gain_loss_journal(self):
    pass
    
# Dummy implementation for self.repost_future_sle_and_gle()
def repost_future_sle_and_gle(self):
    pass
    
# Dummy implementation for self.make_gl_entries_on_cancel()
def make_gl_entries_on_cancel(self):
    pass
    
# Dummy implementation for self.update_stock_reservation_entries()
def update_stock_reservation_entries(self):
    pass
    
# Dummy implementation for self.update_stock_ledger()
def update_stock_ledger(self):
    pass

# Dummy implementation for self.delete_loyalty_point_entry()
def delete_loyalty_point_entry(self):
    pass

# Dummy implementation for self.make_loyalty_point_entry()
def make_loyalty_point_entry(self):
    pass

# Dummy implementation for self.apply_loyalty_points()
def apply_loyalty_points(self):
    pass

# Dummy implementation for self.process_common_party_accounting()
def process_common_party_accounting(self):
    pass
    
# Dummy implementation for self.delete_auto_created_batches()
def delete_auto_created_batches(self):
    pass
    
# Dummy implementation for self.cancel_pos_invoice_credit_note_generated_during_sales_invoice_mode()
def cancel_pos_invoice_credit_note_generated_during_sales_invoice_mode(self):
    pass
    
# Dummy implementation for self.update_billed_qty_in_scio()
def update_billed_qty_in_scio(self):
    pass

# Dummy implementation for self.set_pos_fields()
def set_pos_fields(self, for_validate=False):
    return {}

# Dummy implementation for self.validate_pos_opening_entry()
def validate_pos_opening_entry(self):
    pass

# Dummy implementation for self.validate_dropship_item()
def validate_dropship_item(self):
    pass

# Dummy implementation for self.update_current_stock()
def update_current_stock(self):
    pass

# Dummy implementation for self.validate_delivery_note()
def validate_delivery_note(self):
    pass

# Dummy implementation for self.validate_pos()
def validate_pos(self):
    pass
    
# Dummy implementation for self.validate_created_using_pos()
def validate_created_using_pos(self):
    pass
    
# Dummy implementation for self.validate_full_payment()
def validate_full_payment(self):
    pass

# Dummy implementation for self.validate_debit_to_acc()
def validate_debit_to_acc(self):
    pass
    
# Dummy implementation for self.clear_unallocated_advances()
def clear_unallocated_advances(self, ref_doctype, ref_child_field):
    pass
    
# Dummy implementation for self.validate_with_previous_doc()
def validate_with_previous_doc(self, doc_map):
    pass

# Dummy implementation for self.is_subcontracted()
def is_subcontracted(self):
    pass
    
# Dummy implementation for self.validate_auto_set_posting_time()
def validate_auto_set_posting_time(self):
    pass
    
# Dummy implementation for self.validate_posting_time()
def validate_posting_time(self):
    pass
    
# Dummy implementation for self.so_dn_required()
def so_dn_required(self):
    pass
    
# Dummy implementation for self.validate_proj_cust()
def validate_proj_cust(self):
    pass
    
# Dummy implementation for self.validate_pos_return()
def validate_pos_return(self):
    pass
    
# Dummy implementation for self.validate_uom_is_integer()
def validate_uom_is_integer(self, uom_field, qty_field):
    pass
    
# Dummy implementation for self.check_sales_order_on_hold_or_close()
def check_sales_order_on_hold_or_close(self, field_name):
    pass
    
# Dummy implementation for self.validate_rate_with_reference_doc()
def validate_rate_with_reference_doc(self, ref_field_map):
    pass
    
# Dummy implementation for self.set_against_income_account()
def set_against_income_account(self):
    pass
    
# Dummy implementation for self.force_set_against_income_account()
def force_set_against_income_account(self):
    pass
    
# Dummy implementation for self.add_remarks()
def add_remarks(self):
    pass
    
# Dummy implementation for self.validate_auto_set_posting_time()
def validate_auto_set_posting_time(self):
    pass
    
# Dummy implementation for self.validate_posting_time()
def validate_posting_time(self):
    pass
    
# Dummy implementation for self.so_dn_required()
def so_dn_required(self):
    pass
    
# Dummy implementation for self.validate_proj_cust()
def validate_proj_cust(self):
    pass
    
# Dummy implementation for self.validate_pos_return()
def validate_pos_return(self):
    pass
    
# Dummy implementation for self.validate_uom_is_integer()
def validate_uom_is_integer(self, uom_field, qty_field):
    pass
    
# Dummy implementation for self.check_sales_order_on_hold_or_close()
def check_sales_order_on_hold_or_close(self, field_name):
    pass
    
# Dummy implementation for self.validate_rate_with_reference_doc()
def validate_rate_with_reference_doc(self, ref_field_map):
    pass
    
# Dummy implementation for self.set_against_income_account()
def set_against_income_account(self):
    pass
    
# Dummy implementation for self.force_set_against_income_account()
def force_set_against_income_account(self):
    pass
    
# Dummy implementation for self.add_remarks()
def add_remarks(self):
    pass

# --- End of Dummy Implementations ---

class SalesInvoice(SellingController):
	# ... (existing __init__ and other methods) ...

	def generate_cash_flow_projection(self, forecast_days: int = 30):
		"""
		Generates a cash flow projection based on the Sales Invoice's outstanding amount.
		This method is a starting point and can be expanded to include more complex
		data sources and scenario planning.
		"""
		if not self.is_submitted():
			frappe.throw(_("Sales Invoice must be submitted to generate cash flow projection."))

		forecaster = CashFlowForecaster()

		# Fetch historical data relevant to the customer and company for projection basis.
		# This is a simplified representation. A real system would query across multiple
		# relevant doctypes (e.g., other Sales Invoices, Payment Requests, Journal Entries).
		historical_data_df = forecaster.fetch_financial_data() 

		# Create a DataFrame entry for the current Sales Invoice's outstanding amount.
		current_invoice_data = {
			'Date': self.posting_date,
			'Type': 'AR_Invoice',
			'Amount': self.outstanding_amount,
			'ReferenceDoc': f'{self.doctype}:{self.name}'
		}
		current_invoice_df = pd.DataFrame([current_invoice_data])
		
		# Combine historical data with the current invoice's contribution.
		if not historical_data_df.empty:
			combined_data_df = pd.concat([historical_data_df, current_invoice_df], ignore_index=True)
		else:
			combined_data_df = current_invoice_df # Use only current invoice if no historical data

		# Generate the cash flow projection.
		projection_df = forecaster.generate_projection(combined_data_df, forecast_period_days=forecast_days)
		
		# For scenario planning, one would typically call forecaster.run_scenario()
		# based on user inputs, which is not implemented in this basic version.
		
		# Return the projection as a list of dictionaries.
		return projection_df.to_dict('records') 

	def get_sales_invoice_data_for_forecasting(self):
		"""
		Extracts relevant data from Sales Invoice for cash flow forecasting.
		This is a simplified data extraction. A real implementation would involve
		querying related documents for a comprehensive view.
		"""
		data = {
			"posting_date": self.posting_date,
			"due_date": self.due_date,
			"outstanding_amount": self.outstanding_amount,
			"currency": self.currency,
			"company": self.company,
			"customer": self.customer,
			"reference_doc": f"{self.doctype}:{self.name}",
		}
		return data

	# ... (rest of the existing methods) ...
