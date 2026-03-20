
# Copyright (c) 2024, Gemini and contributors
# License: MIT License. See license.txt

import unittest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

# Assume ERPNext modules are available or mocked appropriately for testing
# In a real ERPNext test environment, you would import frappe and the doctype
# For this example, we'll simulate the objects and methods.

# Mock the ProductionScheduler for easier testing of ProductionPlan logic
class MockProductionScheduler:
    def __init__(self):
        pass

    def load_historical_data(self, data):
        pass # No-op

    def train_model(self):
        # Return a dummy heuristic that sorts by priority, then processing time
        def simple_scheduler_heuristic(tasks_df):
            tasks_df['processing_time'] = tasks_df.get('processing_time', 60)
            tasks_df['priority'] = tasks_df.get('priority', 1)
            tasks_df['idx'] = tasks_df.get('idx', range(len(tasks_df)))
            return tasks_df.sort_values(by=['priority', 'processing_time'], ascending=[False, True])
        self.model = simple_scheduler_heuristic
        return self.model

    def generate_schedule(self, production_tasks, start_time):
        if not production_tasks:
            return []

        df_tasks = pd.DataFrame(production_tasks)
        df_tasks = self.model(df_tasks) # Apply heuristic

        scheduled_tasks = []
        current_time = start_time

        for index, task in df_tasks.iterrows():
            task_start_time = current_time
            task_end_time = task_start_time + timedelta(minutes=task['processing_time'])
            scheduled_tasks.append({
                'item_code': task.get('item_code'),
                'quantity': task.get('quantity'),
                'priority': task.get('priority'),
                'processing_time': task.get('processing_time'),
                'idx': task.get('idx'),
                'planned_start_time': task_start_time,
                'planned_end_time': task_end_time,
            })
            current_time = task_end_time
        return scheduled_tasks

# Mock Frappe Document object and its methods
class MockDocument:
    def __init__(self, doctype, data=None):
        self.doctype = doctype
        self.docstatus = 0
        self.company = "Test Company"
        self.po_items = []
        self.sub_assembly_items = []
        self.reserve_stock = False
        self.production_plan = "PP-00001" # Mock production plan ID

        if data:
            for key, value in data.items():
                setattr(self, key, value)

    def append(self, table_name, row_data):
        table = getattr(self, table_name, [])
        if isinstance(table, list):
            # Assign a mock name if it's a new row and needs one for mapping
            if 'name' not in row_data:
                row_data['name'] = f"mock-{table_name}-{len(table) + 1}"
            if 'idx' not in row_data:
                 row_data['idx'] = len(table) + 1
            table.append(row_data)
            setattr(self, table_name, table)
        else:
            # If it's a DocType table field (e.g., DocTypeTable), use its append method
            table.append(row_data)

    def set(self, field, value):
        setattr(self, field, value)

    def get(self, field, default=None):
        return getattr(self, field, default)

    def db_set(self, field, value, update_modified=True):
        setattr(self, field, value) # Simplified mock

    def update(self, data):
        for key, value in data.items():
            setattr(self, key, value)

    def reload(self):
        pass # Mock reload

    def get_doc_before_save(self):
        return self # Simplified mock

    def is_new(self):
        return True # Assume new for simplification

    def _set_defaults(self):
        # Mocking _set_defaults called on po_items
        pass

    def get_items_from(self):
        return "Sales Order" # Mock value

    def get_so_mr_list(self, field, table):
        return [d.get(field) for d in getattr(self, table, []) if d.get(field)]

    def get_production_items(self):
        # Mock implementation to return data similar to the real method
        item_dict = {}
        for item in self.po_items:
            # Mock processing_time if not set, for scheduler input
            processing_time = 60
            if item.planned_qty:
                processing_time = item.planned_qty * 5

            item_dict[item.idx] = {
                'item_code': item.item_code,
                'quantity': item.planned_qty,
                'priority': item.priority or 1,
                'processing_time': processing_time,
                'idx': item.idx,
                'planned_start_date': item.planned_start_date, # This will be used by scheduler
                'sales_order': item.sales_order,
            }
        for item in self.sub_assembly_items:
            processing_time = 30
            if item.qty:
                processing_time = item.qty * 3
            item_dict[item.idx] = {
                'item_code': item.production_item,
                'quantity': item.qty,
                'priority': item.priority or 2,
                'processing_time': processing_time,
                'idx': item.idx,
                'schedule_date': item.schedule_date, # This will be used by scheduler
                'sales_order': item.sales_order,
            }
        return item_dict

    def apply_optimized_schedule(self):
        # This is the method we are testing
        # It should be called by make_work_order
        mock_historical_data = pd.DataFrame({
            'completed_orders': [100, 120, 150],
            'processing_time_avg': [30, 45, 25],
            'machine_uptime': [0.95, 0.98, 0.92]
        })

        production_tasks = self.get_production_items() # Mock method call
        if not production_tasks:
            print("No production tasks found for scheduling.")
            return

        scheduler = MockProductionScheduler() # Use the mock scheduler
        scheduler.load_historical_data(mock_historical_data)
        scheduler.train_model()

        schedule_start_time = datetime.now()
        scheduled_tasks = scheduler.generate_schedule(list(production_tasks.values()), schedule_start_time)

        po_item_map = {item.idx: item for item in self.po_items}
        sub_assembly_item_map = {item.idx: item for item in self.sub_assembly_items}

        for task in scheduled_tasks:
            idx = task.get('idx')
            if idx is None: continue

            if idx in po_item_map:
                po_item = po_item_map[idx]
                po_item.planned_start_date = task['planned_start_time']
                po_item.planned_end_date = task['planned_end_time']
            elif idx in sub_assembly_item_map:
                sub_item = sub_assembly_item_map[idx]
                sub_item.schedule_date = task['planned_start_time']

        print("Mock: Production schedule optimized.")

    # Mock methods called by make_work_order for isolation
    def make_work_order_for_finished_goods(self, wo_list, default_warehouses): pass
    def make_work_order_for_subassembly_items(self, wo_list, subcontracted_po, default_warehouses): pass
    def make_subcontracted_purchase_order(self, subcontracted_po, purchase_orders): pass
    def show_list_created_message(self, doctype, doc_list=None): pass
    def create_work_order(self, item):
        # Mock create_work_order to return a dummy name and capture args
        mock_wo_name = f"WO-{item.get('item_code')}-{item.get('idx')}"
        if not hasattr(self, '_mock_created_work_orders'):
            self._mock_created_work_orders = []
        self._mock_created_work_orders.append({'item': item, 'name': mock_wo_name})
        return mock_wo_name

    def get_default_warehouse(self, company):
        return {'wip_warehouse': 'WIP Warehouse', 'fg_warehouse': 'FG Warehouse', 'scrap_warehouse': 'Scrap Warehouse'}

# Mock other necessary components
mock_frappe = MagicMock()
mock_frappe.get_doc = lambda doctype, name: MockDocument(doctype, {'name': name}) if name else MockDocument(doctype)
mock_frappe.get_value = lambda dt, dn, field: f"mock-{field}" # Mocking get_value
mock_frappe.db = MagicMock()
mock_frappe.db.get_single_value = lambda dt, field: True # Mocking stock settings
mock_frappe.bold = lambda text: f"<b>{text}</b>"
mock_frappe.msgprint = lambda msg: print(f"MSG: {msg}")
mock_frappe.get_link_to_form = lambda doctype, name: f"<{doctype}#{name}>"
mock_frappe.get_precision = lambda dt, field: 2
mock_frappe.get_all = lambda dt, fields, filters: [] # Mock get_all for simpler cases
mock_frappe.session = MagicMock()
mock_frappe.session.user = "test_user"
mock_frappe.bold = lambda text: text # Mock bold

# Replace frappe with mock for testing
frappe = mock_frappe

# Assume other necessary imports like pandas, datetime are available

class TestProductionPlanScheduling(unittest.TestCase):

    def setUp(self):
        """Set up mock ProductionPlan document."""
        # Mocking the ProductionPlan document and its attributes
        self.production_plan_doc = MockDocument("Production Plan")
        self.production_plan_doc.company = "Test Company"
        self.production_plan_doc.reserve_stock = False
        self.production_plan_doc.po_items = []
        self.production_plan_doc.sub_assembly_items = []

        # Mock default warehouses
        self.production_plan_doc.get_default_warehouse = MagicMock(return_value={'wip_warehouse': 'WIP', 'fg_warehouse': 'FG', 'scrap_warehouse': 'Scrap'})

        # Patch the ProductionScheduler class to use our mock
        self.patcher = unittest.mock.patch('erpnext.manufacturing.ai.production_scheduler.ProductionScheduler', new=MockProductionScheduler)
        self.MockProductionScheduler = self.patcher.start()

        # Mock datetime.now for predictable start times
        self.mock_datetime = unittest.mock.patch('datetime.datetime')
        self.mock_datetime_obj = self.mock_datetime.start()
        self.mock_datetime_obj.now.return_value = datetime(2023, 1, 1, 8, 0, 0)

    def tearDown(self):
        """Clean up mocks."""
        self.patcher.stop()
        self.mock_datetime.stop()

    def test_apply_optimized_schedule_po_items(self):
        """Test apply_optimized_schedule updates po_items correctly."""
        # Setup mock po_items
        self.production_plan_doc.po_items = [
            MockDocument("Production Plan Item", {
                'idx': 1, 'item_code': 'ITEM-001', 'planned_qty': 10,
                'priority': 1, 'planned_start_date': datetime(2023, 1, 1, 8, 0), # Initial date
                'sales_order': 'SO-001', 'sales_order_item': 'SO-ITEM-001'
            }),
            MockDocument("Production Plan Item", {
                'idx': 2, 'item_code': 'ITEM-002', 'planned_qty': 5,
                'priority': 2, 'planned_start_date': datetime(2023, 1, 1, 8, 0),
                'sales_order': 'SO-001', 'sales_order_item': 'SO-ITEM-002'
            }),
        ]
        self.production_plan_doc.sub_assembly_items = [] # No sub-assembly items

        # Manually call the method to test its direct logic
        self.production_plan_doc.apply_optimized_schedule()

        # Assert that dates have been updated
        # The schedule order will be: ITEM-002 (priority 2, shorter time estimate) then ITEM-001 (priority 1)
        # Assuming default processing times: ITEM-002 (5*5=25 mins), ITEM-001 (10*5=50 mins)
        # Start time: 2023-01-01 08:00:00
        expected_start_task2 = datetime(2023, 1, 1, 8, 0, 0)
        expected_end_task2 = expected_start_task2 + timedelta(minutes=25)
        expected_start_task1 = expected_end_task2
        expected_end_task1 = expected_start_task1 + timedelta(minutes=50)

        self.assertEqual(self.production_plan_doc.po_items[0].item_code, 'ITEM-002') # Based on mock scheduler output
        self.assertEqual(self.production_plan_doc.po_items[0].planned_start_date, expected_start_task2)
        self.assertEqual(self.production_plan_doc.po_items[0].planned_end_date, expected_end_task2)

        self.assertEqual(self.production_plan_doc.po_items[1].item_code, 'ITEM-001') # Based on mock scheduler output
        self.assertEqual(self.production_plan_doc.po_items[1].planned_start_date, expected_start_task1)
        self.assertEqual(self.production_plan_doc.po_items[1].planned_end_date, expected_end_task1)


    def test_apply_optimized_schedule_sub_assembly_items(self):
        """Test apply_optimized_schedule updates sub_assembly_items correctly."""
        self.production_plan_doc.po_items = []
        self.production_plan_doc.sub_assembly_items = [
            MockDocument("Production Plan Sub Assembly Item", {
                'idx': 1, 'production_item': 'SUB-ITEM-A', 'qty': 10,
                'priority': 1, 'schedule_date': datetime(2023, 1, 1, 8, 0), # Initial date
            }),
            MockDocument("Production Plan Sub Assembly Item", {
                'idx': 2, 'production_item': 'SUB-ITEM-B', 'qty': 5,
                'priority': 2, 'schedule_date': datetime(2023, 1, 1, 8, 0),
            }),
        ]

        self.production_plan_doc.apply_optimized_schedule()

        # Schedule order: SUB-ITEM-B (priority 2, shorter time estimate 5*3=15 mins), SUB-ITEM-A (priority 1, longer time estimate 10*3=30 mins)
        # Start time: 2023-01-01 08:00:00
        expected_start_subB = datetime(2023, 1, 1, 8, 0, 0)
        expected_end_subB = expected_start_subB + timedelta(minutes=15)
        expected_start_subA = expected_end_subB
        expected_end_subA = expected_start_subA + timedelta(minutes=30)

        self.assertEqual(self.production_plan_doc.sub_assembly_items[0].production_item, 'SUB-ITEM-B')
        self.assertEqual(self.production_plan_doc.sub_assembly_items[0].schedule_date, expected_start_subB)

        self.assertEqual(self.production_plan_doc.sub_assembly_items[1].production_item, 'SUB-ITEM-A')
        self.assertEqual(self.production_plan_doc.sub_assembly_items[1].schedule_date, expected_start_subA)

    def test_apply_optimized_schedule_mixed_items(self):
        """Test apply_optimized_schedule updates both po_items and sub_assembly_items."""
        self.production_plan_doc.po_items = [
            MockDocument("Production Plan Item", {
                'idx': 1, 'item_code': 'ITEM-001', 'planned_qty': 10,
                'priority': 1, 'planned_start_date': datetime(2023, 1, 1, 8, 0),
                'sales_order': 'SO-001', 'sales_order_item': 'SO-ITEM-001'
            }),
        ]
        self.production_plan_doc.sub_assembly_items = [
            MockDocument("Production Plan Sub Assembly Item", {
                'idx': 1, 'production_item': 'SUB-ITEM-A', 'qty': 5,
                'priority': 2, 'schedule_date': datetime(2023, 1, 1, 8, 0),
            }),
        ]

        self.production_plan_doc.apply_optimized_schedule()

        # Scheduler receives tasks: ITEM-001 (prio 1, time 50), SUB-ITEM-A (prio 2, time 15)
        # Order should be SUB-ITEM-A then ITEM-001
        # Start time: 2023-01-01 08:00:00
        expected_start_subA = datetime(2023, 1, 1, 8, 0, 0)
        expected_end_subA = expected_start_subA + timedelta(minutes=15)
        expected_start_item001 = expected_end_subA
        expected_end_item001 = expected_start_item001 + timedelta(minutes=50)

        # Check sub-assembly item update
        self.assertEqual(self.production_plan_doc.sub_assembly_items[0].production_item, 'SUB-ITEM-A')
        self.assertEqual(self.production_plan_doc.sub_assembly_items[0].schedule_date, expected_start_subA)

        # Check po_item update
        self.assertEqual(self.production_plan_doc.po_items[0].item_code, 'ITEM-001')
        self.assertEqual(self.production_plan_doc.po_items[0].planned_start_date, expected_start_item001)
        self.assertEqual(self.production_plan_doc.po_items[0].planned_end_date, expected_end_item001)


    @unittest.mock.patch.object(MockProductionScheduler, 'generate_schedule')
    @unittest.mock.patch.object(MockProductionScheduler, 'load_historical_data')
    @unittest.mock.patch.object(MockProductionScheduler, 'train_model')
    def test_make_work_order_calls_apply_optimized_schedule(self, mock_train, mock_load, mock_generate):
        """Test make_work_order calls apply_optimized_schedule before creating WOs."""
        # Configure mock generate_schedule to return a predictable schedule
        mock_generate.return_value = [
            {'item_code': 'ITEM-001', 'idx': 1, 'planned_start_time': datetime(2023, 1, 1, 9, 0), 'planned_end_time': datetime(2023, 1, 1, 10, 0)},
            {'item_code': 'SUB-ITEM-A', 'idx': 1, 'planned_start_time': datetime(2023, 1, 1, 10, 0), 'planned_end_time': datetime(2023, 1, 1, 11, 0)},
        ]

        # Setup mock po_items and sub_assembly_items with initial dates
        self.production_plan_doc.po_items = [
            MockDocument("Production Plan Item", {'idx': 1, 'item_code': 'ITEM-001', 'planned_qty': 10, 'planned_start_date': datetime(2023, 1, 1, 8, 0)})
        ]
        self.production_plan_doc.sub_assembly_items = [
            MockDocument("Production Plan Sub Assembly Item", {'idx': 1, 'production_item': 'SUB-ITEM-A', 'qty': 5, 'schedule_date': datetime(2023, 1, 1, 8, 0)})
        ]

        # Mock other methods called by make_work_order
        self.production_plan_doc.make_work_order_for_finished_goods = MagicMock()
        self.production_plan_doc.make_work_order_for_subassembly_items = MagicMock()
        self.production_plan_doc.make_subcontracted_purchase_order = MagicMock()
        self.production_plan_doc.show_list_created_message = MagicMock()

        # Call make_work_order
        self.production_plan_doc.make_work_order()

        # Assert that apply_optimized_schedule was called
        self.production_plan_doc.apply_optimized_schedule.assert_called_once()

        # Assert that the dates in the items were updated by apply_optimized_schedule
        self.assertEqual(self.production_plan_doc.po_items[0].planned_start_date, datetime(2023, 1, 1, 9, 0))
        self.assertEqual(self.production_plan_doc.sub_assembly_items[0].schedule_date, datetime(2023, 1, 1, 10, 0))

        # Assert that work order creation methods were called after schedule application
        self.production_plan_doc.make_work_order_for_finished_goods.assert_called_once()
        self.production_plan_doc.make_work_order_for_subassembly_items.assert_called_once()

if __name__ == '__main__':
    unittest.main()
