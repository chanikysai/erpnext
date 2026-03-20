# -*- coding: utf-8 -*-
# Copyright (c) 2023, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
import unittest
from datetime import datetime, timedelta

# Assuming InventoryPredictor is importable from the installed app
try:
	from erpnext.stock.ai.inventory_predictor import InventoryPredictor
except ImportError:
	frappe.log_error("Failed to import InventoryPredictor. Ensure erpnext app is installed correctly.")
	InventoryPredictor = None # Set to None to handle tests gracefully

# Mocking Frappe functions for isolated testing
class MockDoc:
	def __init__(self, **kwargs):
		self.__dict__.update(kwargs)

class MockFrappe:
	def __init__(self):
		self.db = MockDB()
		self.get_doc = self.mock_get_doc
		self.get_list = self.mock_get_list
		self.log_error = lambda *args, **kwargs: None # Mock logger

	def mock_get_doc(self, doctype, name):
		if doctype == "Item" and name == "TESTITEM001":
			return MockDoc(
				name="TESTITEM001",
				is_stock_item=1,
				reorder_levels=[
					MockDoc(warehouse="Warehouse/A", warehouse_reorder_qty=10, warehouse_reorder_level=20),
					MockDoc(warehouse="Warehouse/B", warehouse_reorder_qty=15, warehouse_reorder_level=30),
				],
				lead_time_days=5,
				stock_uom="Nos"
			)
		elif doctype == "Item" and name == "NODATATEST":
			return MockDoc(
				name="NODATATEST",
				is_stock_item=1,
				reorder_levels=[], # No reorder levels
				lead_time_days=5,
				stock_uom="Nos"
			)
		elif doctype == "Item" and name == "NOSTOCKTEST":
			return MockDoc(
				name="NOSTOCKTEST",
				is_stock_item=0, # Not a stock item
				reorder_levels=[],
				lead_time_days=5,
				stock_uom="Nos"
			)
		return None

	def mock_get_list(self, doctype, filters=None, fields=None, order_by=None, limit=None, as_list=False):
		if doctype == "Sales Invoice Item" and filters.get("item_code") == "TESTITEM001":
			return [
				MockDoc(posting_date="2023-10-01", qty=5),
				MockDoc(posting_date="2023-10-05", qty=7),
				MockDoc(posting_date="2023-10-10", qty=6),
				MockDoc(posting_date="2023-10-15", qty=8),
				MockDoc(posting_date="2023-10-20", qty=5),
				MockDoc(posting_date="2023-10-25", qty=7),
				MockDoc(posting_date="2023-10-30", qty=6),
				MockDoc(posting_date="2023-11-01", qty=8), # Last 7 days for moving average calculation
				MockDoc(posting_date="2023-11-02", qty=9),
				MockDoc(posting_date="2023-11-03", qty=7),
				MockDoc(posting_date="2023-11-04", qty=8),
				MockDoc(posting_date="2023-11-05", qty=6),
				MockDoc(posting_date="2023-11-06", qty=7),
				MockDoc(posting_date="2023-11-07", qty=5), # Avg daily sales: (5+7+6+8+5+7+6+8+9+7+8+6+7+5) / 14 = 6.785
			]
		elif doctype == "Delivery Note Item" and filters.get("item_code") == "TESTITEM001":
			return [] # No delivery notes for this example
		elif doctype == "Bin" and filters.get("item_code") == "TESTITEM001" and filters.get("stock_qty", (">", 0)):
			# Simulate current stock: 100 units
			return [MockDoc(total_stock_qty=100)]
		elif doctype == "Bin" and filters.get("item_code") == "NODATATEST":
			return [MockDoc(total_stock_qty=50)] # Some stock, but no sales data
		elif doctype == "Bin" and filters.get("item_code") == "NOSTOCKTEST":
			return [MockDoc(total_stock_qty=0)] # No stock
		return []

class MockDB:
	def get_value(self, doctype, fieldname, as_dict=False):
		if doctype == "Item" and fieldname == "default_warehouse":
			return "Stores"
		return None

	def sql(self, query, as_dict=False):
		# Mocking specific SQL queries if needed, e.g., for calculating average sales from sales data
		if "Sales Invoice Item" in query or "Delivery Note Item" in query:
			return [] # Placeholder for actual sales data query
		return []


@unittest.skipIf(InventoryPredictor is None, "InventoryPredictor not available")
class TestInventoryPredictor(unittest.TestCase):
	def setUp(self):
		# Inject mock Frappe object into the predictor's class context or instance
		# For simplicity, we'll assume the predictor uses frappe directly,
		# and we patch it globally for the test run or mock its dependencies.
		# In a real Frappe test environment, you'd use frappe.patch_module
		self.mock_frappe = MockFrappe()
		# Patching the global 'frappe' might be needed if InventoryPredictor uses it directly without dependency injection.
		# For this example, we assume the InventoryPredictor is designed to work within Frappe's context.

	# --- Test Cases ---

	def test_happy_path_prediction(self):
		"""
		Test a scenario where stock is predicted to run out soon,
		and alerts are generated.
		"""
		# Manually create a predictor instance with mocked data
		# We'll bypass the default __init__ fetching and set data directly for test control.
		# In a real Frappe test, setup would involve creating test data.
		predictor = InventoryPredictor("TESTITEM001")
		predictor.sales_data = pd.DataFrame({
			'quantity': [5, 7, 6, 8, 5, 7, 6, 8, 9, 7, 8, 6, 7, 5]
		}, index=pd.to_datetime([
			"2023-11-07", "2023-11-06", "2023-11-05", "2023-11-04", "2023-11-03",
			"2023-11-02", "2023-11-01", "2023-10-30", "2023-10-25", "2023-10-20",
			"2023-10-15", "2023-10-10", "2023-10-05", "2023-10-01"
		]))
		predictor.current_stock = 100 # units

		# Expected average daily sales: sum(quantities) / num_days = 93 / 38 days approx 2.45
		# Let's use a simple average calculation based on the data provided
		# The actual predictor uses rolling average, let's test that.
		# Last 7 days sales: 9+7+8+6+7+5 = 42. Avg over 7 days = 6
		# With 100 stock and ~6 avg daily sales, stock out in ~16 days.
		# Lead time is 5 days.
		# Alert should be generated if predicted date falls before lead time.
		# days_to_stock_out = 100 / 6 = ~16.67 days
		# predicted_stock_low_date = now + (16.67 - 5) days = now + 11.67 days

		# Reorder Qty for Warehouse A is 10.
		# days_until_reorder_qty = (current_stock - reorder_qty) / avg_daily_sales
		# days_until_reorder_qty = (100 - 10) / 6 = 90 / 6 = 15 days
		# alert_date = now + 15 days. This is greater than lead_time (5 days).
		# So an alert should be generated.

		alerts = predictor.get_reorder_level_alerts()

		self.assertIsNotNone(alerts)
		self.assertIn("Warehouse/A", alerts)
		self.assertIn("Warehouse/B", alerts)
		self.assertEqual(alerts["Warehouse/A"]["reorder_qty"], 10)
		self.assertEqual(alerts["Warehouse/B"]["reorder_qty"], 15)
		self.assertEqual(alerts["Warehouse/A"]["current_stock"], 100)

	def test_edge_case_no_sales_data(self):
		"""
		Test scenario where an item has stock but no historical sales data.
		No prediction should be possible, so no alerts.
		"""
		predictor = InventoryPredictor("NODATATEST")
		# Mocking the internal data fetching to simulate no sales data
		predictor.sales_data = pd.DataFrame(columns=["quantity"])
		predictor.current_stock = 50

		alerts = predictor.get_reorder_level_alerts()

		self.assertIsNone(alerts) # Expecting no alerts

	def test_edge_case_insufficient_data_for_forecast(self):
		"""
		Test scenario with very little sales data, insufficient for a reliable forecast.
		"""
		predictor = InventoryPredictor("TESTITEM001")
		# Simulate only 3 days of data, which is less than the window size (7) for moving average
		predictor.sales_data = pd.DataFrame({
			'quantity': [5, 7, 6]
		}, index=pd.to_datetime([
			"2023-11-05", "2023-11-04", "2023-11-03"
		]))
		predictor.current_stock = 100

		# The predictor should fall back to average or return None if forecast fails
		# In our current implementation, it falls back to overall average if rolling mean fails.
		# Let's check if it still returns alerts with fallback average.
		# Avg = (5+7+6)/3 = 6
		# days_to_stock_out = 100 / 6 = ~16.67 days.
		# This should still trigger an alert.

		alerts = predictor.get_reorder_level_alerts()
		self.assertIsNotNone(alerts)
		self.assertIn("Warehouse/A", alerts)


	def test_error_handling_no_stock(self):
		"""
		Test scenario where item has no current stock.
		No prediction or alerts should be generated.
		"""
		predictor = InventoryPredictor("NOSTOCKTEST")
		predictor.current_stock = 0
		# Add some dummy sales data for completeness, though it shouldn't matter if stock is 0
		predictor.sales_data = pd.DataFrame({'quantity': [10, 12]}, index=pd.to_datetime(["2023-11-01", "2023-11-02"]))

		alerts = predictor.get_reorder_level_alerts()

		self.assertIsNone(alerts) # Expecting no alerts due to zero stock

	def test_error_handling_item_not_stock_item(self):
		"""
		Test scenario where the item is not a stock item.
		Should not generate alerts.
		"""
		predictor = InventoryPredictor("NOSTOCKTEST") # Reusing NOSTOCKTEST for this purpose
		predictor.item_doc.is_stock_item = 0 # Explicitly setting to non-stock
		predictor.current_stock = 100
		predictor.sales_data = pd.DataFrame({'quantity': [10, 12]}, index=pd.to_datetime(["2023-11-01", "2023-11-02"]))


		alerts = predictor.get_reorder_level_alerts()
		self.assertIsNone(alerts) # Expecting no alerts

	# Add more tests here for:
	# - Items with no reorder levels configured
	# - Different lead times and sales velocities
	# - Cases where stock out date is far in the future (no alert needed)
	# - Handling of missing lead_time_days

if __name__ == "__main__":
	unittest.main()
