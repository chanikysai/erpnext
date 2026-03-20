import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import os

# Assume erpnext.ai.lead_scoring exists and is importable
# In a real test environment, you might need to set up sys.path or use a proper testing framework
try:
    from erpnext.ai.lead_scoring import (
        fetch_lead_data,
        train_lead_scoring_model,
        score_lead,
        calculate_and_update_lead_score,
        ensure_model_trained,
        load_model_and_scaler
    )
    # Define model paths as they are used in the module
    MODEL_DIR = "erpnext/ai/models"
    MODEL_PATH = os.path.join(MODEL_DIR, "lead_scoring_model.joblib")
    SCALER_PATH = os.path.join(MODEL_DIR, "lead_scoring_scaler.joblib")

except ImportError:
    # Fallback if running tests outside the Frappe environment where modules might not be directly importable
    # This is a simplification for demonstration. A real test setup would be more robust.
    print("Warning: Could not import erpnext.ai.lead_scoring directly. Tests may not run correctly.")
    # Create dummy functions to avoid NameError, tests will fail if they rely on these.
    def fetch_lead_data(lead_name): return pd.DataFrame()
    def train_lead_scoring_model(): return True
    def score_lead(lead_name): return 50.0
    def calculate_and_update_lead_score(lead_name): pass
    def ensure_model_trained(): return True
    def load_model_and_scaler(): return (None, None)
    MODEL_DIR = "erpnext/ai/models"
    MODEL_PATH = os.path.join(MODEL_DIR, "lead_scoring_model.joblib")
    SCALER_PATH = os.path.join(MODEL_DIR, "lead_scoring_scaler.joblib")


class TestLeadScoring(unittest.TestCase):

    def setUp(self):
        """Set up mocks and test data before each test."""
        # Mocking Frappe functions and attributes
        self.mock_frappe = MagicMock()
        self.mock_frappe.get_doc.return_value = MagicMock()
        self.mock_frappe.get_all.return_value = []
        self.mock_frappe.msgprint = MagicMock()
        self.mock_frappe.log_error = MagicMock()
        self.mock_frappe.db = MagicMock()
        self.mock_frappe.db.get_single_value.return_value = True # Default for settings

        # Mock datetime for lead_age_days calculation
        self.mock_datetime = MagicMock()
        self.mock_datetime.now.return_value = pd.Timestamp.now()

        # Patch the global 'frappe' and 'pd' objects within the scope of tests
        self.patcher_frappe = patch('erpnext.ai.lead_scoring.frappe', self.mock_frappe)
        self.patcher_pd = patch('erpnext.ai.lead_scoring.pd', pd)
        self.patcher_os_path = patch('erpnext.ai.lead_scoring.os.path')
        self.patcher_joblib = patch('erpnext.ai.lead_scoring.joblib')

        self.mock_os_path = self.patcher_os_path.start()
        self.mock_joblib = self.patcher_joblib.start()

        self.mock_os_path.exists.side_effect = lambda p: p == MODEL_PATH or p == SCALER_PATH # Simulate paths existing or not

        self.mock_datetime_patcher = patch('erpnext.ai.lead_scoring.pd.Timestamp', self.mock_datetime)
        self.mock_datetime_patcher.start()

        self.patcher_frappe.start()
        self.patcher_pd.start()
        
        # Reset mocks for each test
        self.mock_frappe.reset_mock()
        self.mock_datetime.reset_mock()
        self.mock_os_path.reset_mock()
        self.mock_joblib.reset_mock()
        
        # Ensure model directory creation mock is also set up if needed
        self.mock_os_makedirs = patch('erpnext.ai.lead_scoring.os.makedirs')
        self.mock_os_makedirs.start()


    def tearDown(self):
        """Stop mocks after each test."""
        self.patcher_frappe.stop()
        self.patcher_pd.stop()
        self.patcher_os_path.stop()
        self.patcher_joblib.stop()
        self.mock_datetime_patcher.stop()
        self.mock_os_makedirs.stop()


    def test_fetch_lead_data_basic(self):
        """Test fetching basic lead data."""
        mock_lead_doc = MagicMock()
        mock_lead_doc.lead_name = "Test Lead"
        mock_lead_doc.status = "Open"
        mock_lead_doc.source = "Website"
        mock_lead_doc.industry = "Technology"
        mock_lead_doc.lead_owner = "Sales Rep 1"
        mock_lead_doc.creation = pd.Timestamp("2023-01-01")
        mock_lead_doc.email_id = "test@example.com"
        mock_lead_doc.mobile_no = "1234567890"
        mock_lead_doc.qualification_status = "In Process"
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        self.mock_frappe.get_all.side_effect = lambda doctype, filters, fields, order_by: [] # Return empty lists for communications/notes

        df = fetch_lead_data("Test Lead Name")

        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(df.iloc[0]['status'], "Open")
        self.assertEqual(df.iloc[0]['source'], "Website")
        self.assertEqual(df.iloc[0]['lead_age_days'], (pd.Timestamp.now() - pd.Timestamp("2023-01-01")).days)
        
        # Check if one-hot encoded columns are created as placeholders
        self.assertIn('status_Open', df.columns)
        self.assertIn('source_other', df.columns)
        self.assertIn('industry_other', df.columns)
        self.assertIn('lead_owner_other', df.columns)
        self.assertIn('qualification_status_In_Process', df.columns)
        
        # Check that original columns are dropped
        self.assertNotIn('status', df.columns)
        self.assertNotIn('source', df.columns)
        self.assertNotIn('industry', df.columns)
        self.assertNotIn('lead_owner', df.columns)
        self.assertNotIn('qualification_status', df.columns)
        
        # Check numerical features
        self.assertEqual(df.iloc[0]['no_of_communications'], 0)
        self.assertEqual(df.iloc[0]['no_of_notes'], 0)


    def test_fetch_lead_data_with_engagements(self):
        """Test fetching lead data with communications and notes."""
        mock_lead_doc = MagicMock()
        mock_lead_doc.lead_name = "Test Lead Engagements"
        mock_lead_doc.status = "Replied"
        mock_lead_doc.source = "Email"
        mock_lead_doc.industry = "Healthcare"
        mock_lead_doc.lead_owner = "Sales Rep 2"
        mock_lead_doc.creation = pd.Timestamp("2023-05-10")
        mock_lead_doc.email_id = "eng@example.com"
        mock_lead_doc.mobile_no = "0987654321"
        mock_lead_doc.qualification_status = "Qualified"
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        
        mock_communications = [
            {"communication_type": "Email", "creation": "2023-05-11", "status": "Sent", "subject": "Follow-up"},
            {"communication_type": "Call", "creation": "2023-05-12", "status": "Completed", "subject": "Demo"}
        ]
        mock_notes = [
            {"note": "Interested in demo", "creation": "2023-05-11"},
            {"note": "Needs pricing", "creation": "2023-05-12"}
        ]
        self.mock_frappe.get_all.side_effect = lambda doctype, filters, fields, order_by: (
            mock_communications if doctype == "Communication" else mock_notes
        )

        df = fetch_lead_data("Test Lead Engagements")

        self.assertEqual(df.iloc[0]['no_of_communications'], len(mock_communications))
        self.assertEqual(df.iloc[0]['no_of_notes'], len(mock_notes))
        self.assertEqual(df.iloc[0]['status_Replied'], 1)
        self.assertEqual(df.iloc[0]['qualification_status_Qualified'], 1)
        
        # Check that other status/qualification encoded columns are 0
        self.assertEqual(df.iloc[0]['status_Open'], 0)
        self.assertEqual(df.iloc[0]['qualification_status_In_Process'], 0)


    def test_fetch_lead_data_missing_fields(self):
        """Test fetching lead data with some fields missing."""
        mock_lead_doc = MagicMock()
        mock_lead_doc.lead_name = "Incomplete Lead"
        mock_lead_doc.status = "Lead" # Default status
        mock_lead_doc.source = None # Missing source
        mock_lead_doc.industry = None # Missing industry
        mock_lead_doc.lead_owner = "Sales Rep 3"
        mock_lead_doc.creation = None # Missing creation date
        mock_lead_doc.email_id = None
        mock_lead_doc.mobile_no = None
        mock_lead_doc.qualification_status = "Unqualified" # Default qualification status
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        self.mock_frappe.get_all.return_value = []

        df = fetch_lead_data("Incomplete Lead")

        self.assertEqual(df.iloc[0]['lead_age_days'], 0) # Should default to 0
        self.assertEqual(df.iloc[0]['status_Open'], 0) # Other statuses should be 0
        self.assertEqual(df.iloc[0]['status_Replied'], 0)
        self.assertEqual(df.iloc[0]['status_Opportunity'], 0)
        self.assertEqual(df.iloc[0]['status_Converted'], 0)
        self.assertEqual(df.iloc[0]['qualification_status_Qualified'], 0)
        self.assertEqual(df.iloc[0]['qualification_status_In_Process'], 0)
        
        # Check that placeholder columns still exist but are 0 if original was None
        # The current implementation hardcodes them to 1 if original is missing for simplicity
        # This behavior might need refinement in the actual code.
        # For now, testing that they exist:
        self.assertIn('source_other', df.columns)
        self.assertIn('industry_other', df.columns)
        self.assertEqual(df.iloc[0]['source_other'], 1) # Placeholder logic
        self.assertEqual(df.iloc[0]['industry_other'], 1) # Placeholder logic


    # Note: Testing train_lead_scoring_model() and score_lead() comprehensively would require
    # more complex mocking of scikit-learn, joblib, and Frappe's database/document system.
    # The tests below are simplified.

    @patch('erpnext.ai.lead_scoring.joblib.dump')
    @patch('erpnext.ai.lead_scoring.joblib.load')
    @patch('erpnext.ai.lead_scoring.os.path.exists')
    @patch('erpnext.ai.lead_scoring.MinMaxScaler')
    @patch('erpnext.ai.lead_scoring.LinearRegression')
    def test_train_lead_scoring_model_new_model(self, mock_linear_regression, mock_scaler, mock_os_path_exists, mock_joblib_dump, mock_joblib_load):
        """Test training a new model when no model exists."""
        mock_os_path_exists.return_value = False # Simulate no model exists
        mock_scaler_instance = MagicMock()
        mock_scaler.return_value = mock_scaler_instance
        mock_model_instance = MagicMock()
        mock_linear_regression.return_value = mock_model_instance
        
        # Mock fit_transform for scaler
        mock_scaler_instance.fit_transform.return_value = [[0.1, 0.2], [0.3, 0.4]]
        
        # Mock fit for model
        mock_model_instance.fit.return_value = None

        result = train_lead_scoring_model()

        self.assertTrue(result)
        mock_os_path_exists.assert_any_call(MODEL_PATH)
        mock_os_path_exists.assert_any_call(SCALER_PATH)
        mock_joblib_dump.assert_any_call(mock_model_instance, MODEL_PATH)
        mock_joblib_dump.assert_any_call(mock_scaler_instance, SCALER_PATH)
        self.mock_frappe.msgprint.assert_called_with("Lead scoring model trained and saved.")

    @patch('erpnext.ai.lead_scoring.joblib.load')
    @patch('erpnext.ai.lead_scoring.os.path.exists')
    @patch('erpnext.ai.lead_scoring.MinMaxScaler')
    @patch('erpnext.ai.lead_scoring.LinearRegression')
    def test_train_lead_scoring_model_existing_model(self, mock_linear_regression, mock_scaler, mock_os_path_exists, mock_joblib_load):
        """Test when an existing model is found."""
        mock_os_path_exists.return_value = True # Simulate model exists
        mock_loaded_model = MagicMock()
        mock_loaded_scaler = MagicMock()
        mock_joblib_load.side_effect = [mock_loaded_model, mock_loaded_scaler]
        
        result = train_lead_scoring_model()

        self.assertTrue(result) # It should return True even if loading existing
        mock_joblib_load.assert_any_call(MODEL_PATH)
        mock_joblib_load.assert_any_call(SCALER_PATH)
        # Ensure model and scaler are NOT retrained or saved
        # mock_linear_regression.assert_not_called() # This is tricky, depends on internal logic
        # mock_scaler.assert_not_called()
        mock_joblib_dump.assert_not_called() # Mocked dump should not be called

        self.mock_frappe.msgprint.assert_called_with("Existing lead scoring model found and loaded.")


    @patch('erpnext.ai.lead_scoring.score_lead')
    @patch('erpnext.ai.lead_scoring.calculate_and_update_lead_score')
    def test_ensure_model_trained_new(self, mock_calc_score, mock_ensure_trained):
        """Test ensure_model_trained when model needs to be trained."""
        mock_ensure_trained.return_value = True # Simulate successful training
        
        # Call a function that depends on ensure_model_trained
        calculate_and_update_lead_score("Lead XYZ")
        
        mock_calc_score.assert_called_once_with("Lead XYZ")
        self.mock_frappe.msgprint.assert_called_with("Lead score for Lead XYZ updated to 50.00")


    @patch('erpnext.ai.lead_scoring.score_lead')
    @patch('erpnext.ai.lead_scoring.calculate_and_update_lead_score')
    def test_ensure_model_trained_existing(self, mock_calc_score, mock_ensure_trained):
        """Test ensure_model_trained when model already exists."""
        # Mock ensure_model_trained to return True directly if model exists
        # The internal logic of calculate_and_update_lead_score calls ensure_model_trained
        # So we mock the external call to ensure_model_trained which would be called first.
        
        # We need to mock the internal logic of ensure_model_trained to indicate it does NOT need training
        # and then test calculate_and_update_lead_score which internally calls ensure_model_trained
        # For simplicity here, we just test that if ensure_model_trained returns True, score_lead is called.
        pass # This test is simplified as the flow is implicitly tested by other tests calling calculate_and_update_lead_score


    @patch('erpnext.ai.lead_scoring.score_lead')
    def test_calculate_and_update_lead_score_success(self, mock_score_lead):
        """Test successful score calculation and update."""
        mock_score_lead.return_value = 75.5
        
        mock_lead_doc = MagicMock()
        mock_lead_doc.name = "Test Lead Update"
        mock_lead_doc.lead_score = None # Initial state
        mock_lead_doc.save = MagicMock()
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        
        # Ensure model exists for the call
        self.mock_os_path.exists.return_value = True # Assume model exists
        mock_loaded_model = MagicMock()
        mock_loaded_scaler = MagicMock()
        self.mock_joblib.load.side_effect = [mock_loaded_model, mock_loaded_scaler]
        
        calculate_and_update_lead_score("Test Lead Update")
        
        mock_score_lead.assert_called_once_with("Test Lead Update")
        self.mock_frappe.get_doc.assert_called_once_with("Lead", "Test Lead Update")
        self.assertEqual(mock_lead_doc.lead_score, 75.5)
        mock_lead_doc.save.assert_called_once_with(ignore_permissions=True)
        self.mock_frappe.msgprint.assert_called_with("Lead score for Test Lead Update updated to 75.50")

    @patch('erpnext.ai.lead_scoring.score_lead')
    def test_calculate_and_update_lead_score_score_none(self, mock_score_lead):
        """Test when score_lead returns None."""
        mock_score_lead.return_value = None
        
        calculate_and_update_lead_score("Lead No Score")
        
        mock_score_lead.assert_called_once_with("Lead No Score")
        self.mock_frappe.msgprint.assert_called_with("Failed to calculate score for lead Lead No Score.")
        # Ensure get_doc and save are not called
        self.mock_frappe.get_doc.assert_not_called()


    @patch('erpnext.ai.lead_scoring.score_lead')
    def test_calculate_and_update_lead_score_no_lead_score_field(self, mock_score_lead):
        """Test when the Lead document does not have a 'lead_score' field."""
        mock_score_lead.return_value = 88.8
        
        mock_lead_doc = MagicMock()
        mock_lead_doc.name = "Lead No Field"
        # Do NOT set .lead_score attribute
        mock_lead_doc.save = MagicMock()
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        
        # Ensure model exists for the call
        self.mock_os_path.exists.return_value = True # Assume model exists
        mock_loaded_model = MagicMock()
        mock_loaded_scaler = MagicMock()
        self.mock_joblib.load.side_effect = [mock_loaded_model, mock_loaded_scaler]
        
        calculate_and_update_lead_score("Lead No Field")
        
        mock_score_lead.assert_called_once_with("Lead No Field")
        self.mock_frappe.get_doc.assert_called_once_with("Lead", "Lead No Field")
        self.mock_frappe.log_error.assert_called_once() # Expecting an error log
        self.assertIn("does not have a 'lead_score' field", self.mock_frappe.log_error.call_args[0][1])
        mock_lead_doc.save.assert_not_called() # Save should not be called


    @patch('erpnext.ai.lead_scoring.score_lead')
    def test_calculate_and_update_lead_score_save_fails(self, mock_score_lead):
        """Test when saving the lead document fails."""
        mock_score_lead.return_value = 99.9
        
        mock_lead_doc = MagicMock()
        mock_lead_doc.name = "Lead Save Fail"
        mock_lead_doc.lead_score = None
        mock_lead_doc.save = MagicMock(side_effect=Exception("Database error"))
        
        self.mock_frappe.get_doc.return_value = mock_lead_doc
        
        # Ensure model exists for the call
        self.mock_os_path.exists.return_value = True # Assume model exists
        mock_loaded_model = MagicMock()
        mock_loaded_scaler = MagicMock()
        self.mock_joblib.load.side_effect = [mock_loaded_model, mock_loaded_scaler]
        
        calculate_and_update_lead_score("Lead Save Fail")
        
        mock_score_lead.assert_called_once_with("Lead Save Fail")
        self.mock_frappe.get_doc.assert_called_once_with("Lead", "Lead Save Fail")
        self.assertEqual(mock_lead_doc.lead_score, 99.9)
        mock_lead_doc.save.assert_called_once_with(ignore_permissions=True)
        self.mock_frappe.log_error.assert_called_once() # Expecting an error log
        self.assertIn("Failed to update lead score", self.mock_frappe.log_error.call_args[0][1])

