# Copyright (c) 2024, Gemini Inc. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe import _, bold

from erpnext.manufacturing.doctype.bom.bom import BOM, BOMItem

class BOMOptimizer:
	def __init__(self, bom_doc: BOM):
		self.bom = bom_doc
		self.suggestions = []

	def analyze_bom(self):
		"""
		Analyzes the BOM and its items to identify potential cost-saving alternatives
		and manufacturing efficiencies.
		"""
		if not self.bom:
			frappe.throw(_("BOM document is not provided."))

		self.analyze_component_costs()
		self.analyze_lead_times()
		# Further analysis can be added here, e.g., material properties, supplier reliability, etc.

		return self.suggestions

	def analyze_component_costs(self):
		"""
		Compares current component costs against potential alternatives.
		This is a placeholder and would involve fetching external data or using
		pre-defined alternative parts with cost data.
		"""
		for item in self.bom.items:
			# Placeholder logic: Assume we have a way to get alternative costs
			# In a real scenario, this would involve database lookups, API calls, etc.
			# For now, we'll just simulate a suggestion if the current item is expensive.

			# Simulate current cost (using rate if available, otherwise a dummy value)
			current_rate = item.rate or 0
			current_amount = item.amount or 0

			# Simulate finding a cheaper alternative
			# In a real system, you would query for alternative items based on item_code,
			# and compare their rates, lead times, etc.
			alternative_rate = current_rate * 0.9 # Simulate 10% cost saving
			if current_rate > 10 and alternative_rate < current_rate: # Only suggest if current rate is > 10 and alternative is cheaper
				self.suggestions.append({
					"type": "Cost Saving",
					"item_code": item.item_code,
					"item_name": item.item_name,
					"bom_item_row": item.idx,
					"current_rate": current_rate,
					"suggested_rate": round(alternative_rate, 4),
					"potential_saving_per_unit": round(current_rate - alternative_rate, 4),
					"suggested_action": _("Consider replacing with an alternative item."),
					"details": _("Potential cost saving of {0}% per unit for item {1}").format(
						round(((current_rate - alternative_rate) / current_rate) * 100, 2) if current_rate else 0,
						item.item_code
					)
				})

	def analyze_lead_times(self):
		"""
		Analyzes component lead times and suggests alternatives with shorter lead times.
		This is a placeholder and would require access to supplier lead time data.
		"""
		# This function is a placeholder. A real implementation would require
		# accessing supplier data or item lead time configurations.
		pass

	# Potentially add methods for:
	# - analyze_material_properties(self, item_code)
	# - analyze_supplier_reliability(self, item_code)
	# - suggest_material_substitutions(self, item_code)


def optimize_bom(bom_name: str):
	"""
	Public function to trigger BOM optimization.
	"""
	bom_doc = frappe.get_doc("BOM", bom_name)
	optimizer = BOMOptimizer(bom_doc)
	suggestions = optimizer.analyze_bom()

	# Optionally, you could store these suggestions in a new DocType,
	# or return them directly to the UI for display.
	frappe.cache().set_value(f"bom_optimization_suggestions:{bom_name}", suggestions)

	return suggestions

