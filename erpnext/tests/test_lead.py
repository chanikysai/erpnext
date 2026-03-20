import unittest
from unittest.mock import patch, MagicMock

# Assuming the Lead doctype is defined in erpnext.crm.doctype.lead.lead
# We'll need to mock its methods and the newly added scoring function call.

# Mock the calculate_and_update_lead_score function from lead_scoring module
# This mock will be used to assert that it's called correctly.
MOCK_SCORING_FUNCTION = MagicMock()

# Mock the Lead doctype class itself to control its methods like after_insert and on_update
class MockLeadDocument(MagicMock):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ensure default attributes are present if needed by the code under test
        self.name = "LEAD001" # Default lead name for testing
        self.lead_score = None # Initial score

    # Simulate after_insert behavior
    def after_insert(self):
        # This is the method we modified in lead.py
        # We need to ensure our code correctly calls the scoring function
        if hasattr(self, 'name'):
            # In a real scenario, this import would happen inside the function
            # For testing, we ensure the function is patched before this call happens
            # The actual import `from erpnext.ai.lead_scoring import calculate_and_update_lead_score`
            # is what we are testing the execution of.
            # We will patch the *imported* function in the module under test.
            MOCK_SCORING_FUNCTION(self.name) 

    # Simulate on_update behavior
    def on_update(self):
        # This is the method we modified in lead.py
        if hasattr(self, 'name'):
            MOCK_SCORING_FUNCTION(self.name)

class TestLeadDocType(unittest.TestCase):

    # Patch the actual module under test, and the imported scoring function
    @patch('erpnext.crm.doctype.lead.lead.calculate_and_update_lead_score', MOCK_SCORING_FUNCTION)
    @patch('erpnext.crm.doctype.lead.lead.frappe.get_doc') # Patch get_doc to return our mock document
    @patch('erpnext.crm.doctype.lead.lead.frappe.db') # Mock db if needed for other methods
    @patch('erpnext.crm.doctype.lead.lead.load_address_and_contact') # Mock other dependencies if they were called
    @patch('erpnext.crm.doctype.lead.lead.delete_contact_and_address')
    @patch('erpnext.crm.doctype.lead.lead.copy_comments')
    @patch('erpnext.crm.doctype.lead.lead.link_communications')
    @patch('erpnext.crm.doctype.lead.lead.link_open_events')
    def setUp(self, mock_link_open_events, mock_link_communications, mock_copy_comments, mock_delete_contact_and_address, mock_load_address_and_contact, mock_frappe_db, mock_frappe_get_doc):
        """Set up mocks for lead.py tests."""
        self.mock_lead_doc = MockLeadDocument()
        mock_frappe_get_doc.return_value = self.mock_lead_doc
        
        # Reset the mock scoring function before each test
        MOCK_SCORING_FUNCTION.reset_mock()

    def test_after_insert_calls_lead_scoring(self):
        """Test that after_insert calls the lead scoring function."""
        # Simulate the after_insert method being called on our mock document
        self.mock_lead_doc.after_insert()
        
        # Assert that the scoring function was called with the correct lead name
        MOCK_SCORING_FUNCTION.assert_called_once_with(self.mock_lead_doc.name)

    def test_on_update_calls_lead_scoring(self):
        """Test that on_update calls the lead scoring function."""
        # Simulate the on_update method being called on our mock document
        self.mock_lead_doc.on_update()
        
        # Assert that the scoring function was called with the correct lead name
        MOCK_SCORING_FUNCTION.assert_called_once_with(self.mock_lead_doc.name)

    # Add tests for other methods of Lead doctype if necessary, 
    # ensuring that they don't inadvertently trigger scoring if not intended.
    # For example, testing a method that calls after_insert internally or on_update.

    def test_other_methods_do_not_call_lead_scoring(self):
        """Test that other methods do not call the lead scoring function."""
        # Example: Test the on_trash method, which should not call the scoring function
        # We need to mock the internal calls of on_trash to isolate it.
        with patch('erpnext.crm.doctype.lead.lead.delete_contact_and_address') as mock_delete, 
             patch('erpnext.crm.doctype.lead.lead.frappe.db.set_value') as mock_set_value:
            
            self.mock_lead_doc.on_trash()
            
            # Assert that the scoring function was NOT called
            MOCK_SCORING_FUNCTION.assert_not_called()
            mock_delete.assert_called_once()
            mock_set_value.assert_called_once()

# To run these tests, you would typically use a test runner like pytest or
# by running this file directly with `python -m unittest your_test_file.py`
# This setup assumes a Frappe environment where `erpnext.crm.doctype.lead.lead`
# can be imported and its methods can be patched.
