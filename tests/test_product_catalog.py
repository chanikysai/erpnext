
# Copyright (c) 2024, Your Name and contributors
# License: MIT License (https://opensource.org/licenses/MIT)

import unittest
from frappe.tests.utils import FrappeTestCase
import frappe

# Assuming the product catalog page logic is primarily in JavaScript
# and server-side data fetching would be via API endpoints.
# For this test, we'll focus on simulating the data and UI interactions.

class TestProductCatalog(FrappeTestCase):

    def setUp(self):
        # Clear existing data if necessary, or set up mock data
        frappe.db.delete("Item", {"is_stock_item": 1}) # Ensure clean state for items

        # Create some sample items to act as products
        self.products = []
        for i in range(5):
            item_data = {
                "doctype": "Item",
                "item_code": f"PROD{i:03}",
                "item_name": f"Sample Product {i+1}",
                "description": f"This is a sample product description for product {i+1}.",
                "is_stock_item": 1,
                "standard_rate": 10.00 + i * 2.50,
                "image": f"/files/product_{i+1}.png", # Mock image path
                "currency": "USD",
                "brand": f"Brand {i % 2 + 1}" # For filtering
            }
            item = frappe.get_doc(item_data)
            item.insert(ignore_permissions=True)
            self.products.append(item.as_dict())

        # Add a product with no image
        item_no_img_data = {
            "doctype": "Item",
            "item_code": "PROD999",
            "item_name": "Product No Image",
            "description": "This product has no image.",
            "is_stock_item": 1,
            "standard_rate": 5.00,
            "currency": "USD",
            "brand": "Brand 1"
        }
        item_no_img = frappe.get_doc(item_no_img_data)
        item_no_img.insert(ignore_permissions=True)
        self.products.append(item_no_img.as_dict())

        # Mock the API response for fetching products and filters
        frappe.mock_api({
            "erpnext.ecommerce.api.get_products": {
                "message": {"products": self.products}
            },
            "erpnext.ecommerce.api.get_catalog_filters": {
                "message": {
                    "filters": [
                        {"fieldname": "brand", "label": "Brand", "type": "Dropdown", "options": [{"value": "Brand 1", "label": "Brand 1"}, {"value": "Brand 2", "label": "Brand 2"}]},
                        {"fieldname": "standard_rate", "label": "Price Range", "type": "Range"}
                    ]
                }
            }
        })

    # Test Case 1: Product data is fetched and displayed correctly
    def test_product_data_rendering(self):
        # Simulate fetching products and rendering them
        # This test would ideally involve rendering the HTML and parsing it,
        # or testing the JS functions that render the product cards.
        # For now, we simulate the data and check if it's formatted correctly.

        # Accessing the JavaScript functions directly is not feasible in this setup.
        # Instead, we'll assert properties of the data that would be rendered.
        # This test assumes the `renderProductCard` function correctly uses `product.item_name`, `product.image`, `product.description`, `product.formatted_price`.

        # Check if at least one product is rendered (simulating the frontend logic)
        # We can't directly interact with the DOM here. We'll check the data source.
        self.assertEqual(len(self.products), 6) # Total products created

        # Check formatting of price
        product_with_price = next(p for p in self.products if p['item_code'] == 'PROD000')
        self.assertIn('$10.00', product_with_price['formatted_price']) # Assuming USD and default formatting

        # Check image fallback
        product_no_image = next(p for p in self.products if p['item_code'] == 'PROD999')
        self.assertEqual(product_no_image['image'], '/assets/erpnext/img/no_image.png')

    # Test Case 2: Filtering and Sorting
    def test_filtering_and_sorting(self):
        # Simulate applying filters and sorting via JS functions (conceptually)

        # Product data is set up in setUp.
        # We simulate the filtering logic here.

        # Filter by Brand 'Brand 1'
        filtered_by_brand = [p for p in self.products if p.get('brand') == 'Brand 1']
        self.assertEqual(len(filtered_by_brand), 3) # PROD000, PROD002, PROD999

        # Filter by Price Range (e.g., Min 8, Max 12)
        filtered_by_price = [p for p in filtered_by_brand if p['standard_rate'] >= 8.00 and p['standard_rate'] <= 12.00]
        self.assertEqual(len(filtered_by_price), 2) # PROD000, PROD002

        # Sort by Price (Ascending)
        sorted_products = sorted(self.products, key=lambda x: x.get('standard_rate', 0))
        self.assertEqual(sorted_products[0]['item_code'], 'PROD999') # Price 5.00
        self.assertEqual(sorted_products[1]['item_code'], 'PROD000') # Price 10.00

        # Sort by Price (Descending)
        sorted_products_desc = sorted(self.products, key=lambda x: x.get('standard_rate', 0), reverse=True)
        self.assertEqual(sorted_products_desc[0]['item_code'], 'PROD004') # Price 20.00
        self.assertEqual(sorted_products_desc[1]['item_code'], 'PROD003') # Price 17.50

    # Test Case 3: Search functionality
    def test_search_functionality(self):
        # Simulate search term "product 3"
        search_term = "product 3"
        # Products matching "product 3" in item_name or item_code
        # PROD002 (Sample Product 3)
        matching_products = [p for p in self.products if search_term.lower() in p['item_name'].lower() or search_term.lower() in p['item_code'].lower()]
        self.assertEqual(len(matching_products), 1)
        self.assertEqual(matching_products[0]['item_code'], 'PROD002')

        # Simulate search term "prod"
        search_term_prod = "prod"
        matching_products_prod = [p for p in self.products if search_term_prod.lower() in p['item_name'].lower() or search_term_prod.lower() in p['item_code'].lower()]
        self.assertEqual(len(matching_products_prod), 6) # All products match 'prod' in item_code

    # Test Case 4: Loading and Empty States (Conceptual - requires DOM manipulation testing which is complex here)
    # This test would verify that skeleton loaders are shown during fetch, and empty/error states are displayed correctly.
    # For this framework, we focus on data and API simulation.

    # Test Case 5: UI/UX elements rendering (e.g. buttons, tooltips)
    # This would also require DOM inspection or mocking JS rendering.

    def tearDown(self):
        # Clean up created items
        for product_data in self.products:
            frappe.delete_doc("Item", product_data['item_code'], ignore_permissions=True)
        frappe.clear_mocked("api")

