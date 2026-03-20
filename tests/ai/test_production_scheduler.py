
# Copyright (c) 2024, Gemini and contributors
# License: MIT License. See license.txt

import unittest
from datetime import datetime, timedelta
import pandas as pd

# Assuming ProductionScheduler is in erpnext.manufacturing.ai
# In a real project, you would use:
# from erpnext.manufacturing.ai.production_scheduler import ProductionScheduler
# For testing purposes, we'll import the class directly if it's in the same scope or mock it.
# As we've just created the file, let's assume it's accessible.
from erpnext.manufacturing.ai.production_scheduler import ProductionScheduler


class TestProductionScheduler(unittest.TestCase):

    def setUp(self):
        """Set up for test methods."""
        self.scheduler = ProductionScheduler()
        # Mock historical data
        self.mock_historical_data = pd.DataFrame({
            'completed_orders': [100, 120, 150],
            'processing_time_avg': [30, 45, 25], # minutes
            'machine_uptime': [0.95, 0.98, 0.92]
        })
        self.scheduler.load_historical_data(self.mock_historical_data)
        self.scheduler.train_model() # Trains the dummy model/heuristic

    def test_generate_schedule_basic(self):
        """Test basic scheduling with multiple tasks of varying priorities and durations."""
        production_tasks = [
            {'item_code': 'Task1', 'quantity': 10, 'priority': 1, 'processing_time': 60, 'idx': 0},
            {'item_code': 'Task2', 'quantity': 5, 'priority': 2, 'processing_time': 45, 'idx': 1},
            {'item_code': 'Task3', 'quantity': 15, 'priority': 1, 'processing_time': 90, 'idx': 2},
            {'item_code': 'Task4', 'quantity': 8, 'priority': 3, 'processing_time': 120, 'idx': 3},
        ]
        start_time = datetime(2023, 1, 1, 8, 0, 0) # 8:00 AM on Jan 1, 2023
        schedule = self.scheduler.generate_schedule(production_tasks, start_time)

        # Expected order based on priority (higher first) then processing_time (shorter first)
        # Priority 3: Task4 (120 mins)
        # Priority 2: Task2 (45 mins)
        # Priority 1: Task1 (60 mins), Task3 (90 mins) - Task1 should come before Task3 due to shorter time
        self.assertEqual(len(schedule), 4)
        self.assertEqual(schedule[0]['item_code'], 'Task4') # Highest priority task
        self.assertEqual(schedule[1]['item_code'], 'Task2') # Next priority task
        self.assertEqual(schedule[2]['item_code'], 'Task1') # Next priority, shorter time
        self.assertEqual(schedule[3]['item_code'], 'Task3') # Last task

        # Check time calculations for the first few tasks
        self.assertEqual(schedule[0]['planned_start_time'], start_time)
        self.assertEqual(schedule[0]['planned_end_time'], start_time + timedelta(minutes=120))
        self.assertEqual(schedule[1]['planned_start_time'], schedule[0]['planned_end_time'])
        self.assertEqual(schedule[1]['planned_end_time'], schedule[1]['planned_start_time'] + timedelta(minutes=45))
        self.assertEqual(schedule[2]['planned_start_time'], schedule[1]['planned_end_time'])
        self.assertEqual(schedule[2]['planned_end_time'], schedule[2]['planned_start_time'] + timedelta(minutes=60))

    def test_generate_schedule_empty_tasks(self):
        """Test generating schedule with an empty task list."""
        production_tasks = []
        start_time = datetime.now()
        schedule = self.scheduler.generate_schedule(production_tasks, start_time)
        self.assertEqual(len(schedule), 0)

    def test_generate_schedule_missing_fields(self):
        """Test scheduling with tasks missing optional fields like priority or processing_time."""
        production_tasks = [
            {'item_code': 'TaskA', 'quantity': 5, 'idx': 0}, # Missing priority and processing_time
            {'item_code': 'TaskB', 'quantity': 10, 'priority': 2, 'idx': 1}, # Missing processing_time
        ]
        start_time = datetime(2023, 1, 1, 9, 0, 0)
        schedule = self.scheduler.generate_schedule(production_tasks, start_time)

        self.assertEqual(len(schedule), 2)
        # TaskA should use default priority (1) and default processing_time (60)
        # TaskB should use priority 2 and default processing_time (60)
        # TaskA has lower priority (1) than TaskB (2), so TaskB should come first.
        self.assertEqual(schedule[0]['item_code'], 'TaskB')
        self.assertEqual(schedule[1]['item_code'], 'TaskA')

        # Check times for TaskB (higher priority)
        self.assertEqual(schedule[0]['planned_start_time'], start_time)
        self.assertEqual(schedule[0]['planned_end_time'], start_time + timedelta(minutes=60)) # Default processing_time

        # Check times for TaskA (lower priority)
        self.assertEqual(schedule[1]['planned_start_time'], schedule[0]['planned_end_time'])
        self.assertEqual(schedule[1]['planned_end_time'], schedule[1]['planned_start_time'] + timedelta(minutes=60)) # Default processing_time

    def test_generate_schedule_with_due_date(self):
        """Test if due_date is considered (though current model only sorts by priority/duration)."""
        # The current simple heuristic does not strictly use due_date for sorting,
        # but it should be present in the output.
        production_tasks = [
            {'item_code': 'Task1', 'quantity': 10, 'priority': 1, 'processing_time': 60, 'due_date': datetime(2023, 1, 1, 12, 0), 'idx': 0},
            {'item_code': 'Task2', 'quantity': 5, 'priority': 2, 'processing_time': 45, 'due_date': datetime(2023, 1, 1, 10, 0), 'idx': 1},
        ]
        start_time = datetime(2023, 1, 1, 8, 0, 0)
        schedule = self.scheduler.generate_schedule(production_tasks, start_time)

        # Task2 has higher priority, so it should come first.
        self.assertEqual(schedule[0]['item_code'], 'Task2')
        self.assertEqual(schedule[1]['item_code'], 'Task1')

        # Check if due_date is passed through (not used for sorting in this simple model)
        self.assertEqual(schedule[0]['due_date'], datetime(2023, 1, 1, 10, 0))
        self.assertEqual(schedule[1]['due_date'], datetime(2023, 1, 1, 12, 0))

    def test_generate_schedule_identical_priorities_and_times(self):
        """Test when tasks have identical priorities and processing times."""
        production_tasks = [
            {'item_code': 'TaskA', 'quantity': 10, 'priority': 1, 'processing_time': 60, 'idx': 0},
            {'item_code': 'TaskB', 'quantity': 5, 'priority': 1, 'processing_time': 60, 'idx': 1},
            {'item_code': 'TaskC', 'quantity': 15, 'priority': 1, 'processing_time': 60, 'idx': 2},
        ]
        start_time = datetime(2023, 1, 1, 8, 0, 0)
        schedule = self.scheduler.generate_schedule(production_tasks, start_time)

        self.assertEqual(len(schedule), 3)
        # Order might depend on DataFrame's internal sorting stability or idx if it were used for secondary sort.
        # For this test, we expect them to be in the order they appear after sorting by idx if times/priorities are same.
        # Or, based on their original order if idx is not explicitly used by sort_values for tie-breaking.
        # Let's check if they are sequential and times are correct.
        self.assertEqual(schedule[0]['item_code'], 'TaskA') # Based on initial order and idx
        self.assertEqual(schedule[1]['item_code'], 'TaskB')
        self.assertEqual(schedule[2]['item_code'], 'TaskC')

        # Check time calculations
        self.assertEqual(schedule[0]['planned_start_time'], start_time)
        self.assertEqual(schedule[0]['planned_end_time'], start_time + timedelta(minutes=60))
        self.assertEqual(schedule[1]['planned_start_time'], schedule[0]['planned_end_time'])
        self.assertEqual(schedule[1]['planned_end_time'], schedule[1]['planned_start_time'] + timedelta(minutes=60))
        self.assertEqual(schedule[2]['planned_start_time'], schedule[1]['planned_end_time'])
        self.assertEqual(schedule[2]['planned_end_time'], schedule[2]['planned_start_time'] + timedelta(minutes=60))

if __name__ == '__main__':
    unittest.main()
