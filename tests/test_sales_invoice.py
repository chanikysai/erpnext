import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta
import pandas as pd

# Mocking frappe module and its components for testing
class MockFrappe:
    class DocType:
        def __init__(self, name):
            self.name = name
            self.docstatus = 0 # Default to Draft

    def get_doc(self, doctype, name):
        # Mock document retrieval
        mock_doc = MagicMock()
        mock_doc.doctype = doctype
        mock_doc.name = name
        mock_doc.docstatus = 0 # Default to Draft
        mock_doc.is_submitted = MagicMock(return_value=False)
        mock_doc.posting_date = datetime.now().date()
        mock_doc.creation = datetime.now()
        mock_doc.outstanding_amount = 1000.0
        mock_doc.currency = "USD"
        mock_doc.company = "Test Company"
        mock_doc.customer = "Test Customer"
        mock_doc.party = "Test Customer"
        mock_doc.transaction_date = datetime.now().date()
        mock_doc.creation = datetime.now()
        mock_doc.outstanding_amount = 1500.0
        mock_doc.currency = "INR"
        mock_doc.company = "Test Company"
        mock_doc.party = "Test Customer"
        mock_doc.reference_doctype = "Sales Invoice"
        mock_doc.reference_name = "SINV-00001"
        mock_doc.due_date = datetime.now().date() + timedelta(days=30)
        mock_doc.is_submitted = MagicMock(return_value=(mock_doc.docstatus == 1))
        return mock_doc

    def get_list(self, doctype, filters=None, fields=None, order_by=None, limit=None):
        # Mock get_list for sales invoice
        if doctype == "Sales Invoice":
            return [
                {
                    "name": "SINV-00001", "posting_date": datetime.now().date(), "due_date": datetime.now().date() + timedelta(days=30),
                    "outstanding_amount": 1000.0, "currency": "INR", "conversion_rate": 1.0, "company": "Test Company", "customer": "Test Customer"
                },
                {
                    "name": "SINV-00002", "posting_date": datetime.now().date() - timedelta(days=5), "due_date": datetime.now().date() - timedelta(days=5) + timedelta(days=30),
                    "outstanding_amount": 1500.0, "currency": "INR", "conversion_rate": 1.0, "company": "Test Company", "customer": "Test Customer"
                }
            ]
        return []

    def db_get_value(self, doctype, name, fieldname, as_dict=False):
        # Mock db_get_value for various fields
        if doctype == "Company" and fieldname == "default_currency": return "INR"
        if doctype == "Account" and name == "Bank/Current/Checking Account": return "INR"
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "docstatus": return 1 # Assume submitted
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "outstanding_amount": return 500.0
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "posting_date": return datetime.now().date()
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "due_date": return datetime.now().date() + timedelta(days=30)
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "currency": return "INR"
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "company": return "Test Company"
        if doctype == "Sales Invoice" and name == "SINV-00001" and fieldname == "customer": return "Test Customer"

        return None

    def get_cached_value(self, doctype, name, fieldname):
        # Mock cached values
        if doctype == "Company" and name == "Test Company" and fieldname == "default_currency": return "INR"
        if doctype == "Account" and name == "Bank/Current/Checking Account" and fieldname == "account_currency": return "INR"
        return None

    def throw(self, msg, title=None, exc=None):
        raise Exception(f"{title}: {msg}" if title else msg)

    def msgprint(self, msg, raise_exception=None):
        print(f"MSG: {msg}")
        if raise_exception:
            raise Exception(msg)

    def get_single_value(self, doctype, fieldname, cache=True):
        if doctype == "Selling Settings" and fieldname == "enable_discount_accounting": return "1"
        if doctype == "POS Settings" and fieldname == "post_change_gl_entries": return "0"
        return None
        
    def defaults(self):
        return MagicMock()
    defaults().get_defaults = MagicMock(return_value={"company": "Test Company"})

    def session(self):
        return MagicMock()
    session.user = "test_user"

    # Mocking pandas DataFrame toDict method for assertions
    def mock_to_dict(self, orient='records'):
        # Simulate to_dict for pandas DataFrame
        return [dict(row) for row in self.itertuples(index=False)]

frappe = MockFrappe()
pd.DataFrame.to_dict = MockFrappe.mock_to_dict # Patch pandas DataFrame to_dict

# Mock CashFlowForecaster for isolation
class MockCashFlowForecaster:
    def fetch_financial_data(self):
        # Mock data simulating AR entries for a customer
        data = {
            'Date': pd.to_datetime(['2023-01-01', '2023-01-05', '2023-01-10', '2023-01-15', '2023-01-20']),
            'Type': ['AR_Invoice', 'AR_Invoice', 'AR_Invoice', 'AR_Invoice', 'AR_Invoice'],
            'Amount': [1000.0, 1500.0, 1200.0, 1300.0, 1600.0],
            'ReferenceDoc': ['SINV-OLD-001', 'SINV-OLD-002', 'SINV-OLD-003', 'SINV-OLD-004', 'SINV-OLD-005']
        }
        return pd.DataFrame(data)

    def generate_projection(self, historical_data: pd.DataFrame, forecast_period_days: int = 30) -> pd.DataFrame:
        if historical_data.empty:
            return pd.DataFrame({'Date': pd.to_datetime([]), 'Projected_Amount': []})

        # Basic linear projection for testing
        last_date = historical_data['Date'].max()
        projection_dates = pd.date_range(start=last_date + timedelta(days=1), periods=forecast_period_days, freq='D')
        
        total_amount = historical_data['Amount'].sum()
        
        # Simplified projection logic: average daily change applied to the sum of historical data
        if len(historical_data) > 1:
            daily_changes = historical_data.set_index('Date')['Amount'].diff()
            avg_daily_change = daily_changes.mean()
        elif len(historical_data) == 1:
            avg_daily_change = historical_data['Amount'].iloc[0] / (historical_data['Date'].iloc[0] - historical_data['Date'].min()).days if (historical_data['Date'].iloc[0] - historical_data['Date'].min()).days > 0 else 0
        else:
            avg_daily_change = 0
            
        # If no historical data, use 0 as a base or a default
        base_amount = total_amount if not historical_data.empty else 0

        projection_amounts = [base_amount + (i + 1) * avg_daily_change for i in range(forecast_period_days)]

        projection_df = pd.DataFrame({
            'Date': projection_dates,
            'Projected_Amount': projection_amounts
        })
        return projection_df

    def run_scenario(self, historical_data: pd.DataFrame, scenario_params: dict, forecast_period_days: int = 30) -> pd.DataFrame:
        # Mock scenario run
        current_projection = self.generate_projection(historical_data.copy(), forecast_period_days)
        return current_projection

# Import SalesInvoice from the actual path (or mock it if necessary for standalone testing)
# Assuming the SalesInvoice class is available in the context or can be imported.
# If not, we might need to mock the SalesInvoice class itself.
try:
    from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice
except ImportError:
    # Define a mock SalesInvoice class if the actual one cannot be imported
    class SalesInvoice(MagicMock):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.doctype = "Sales Invoice"
            self.name = "SINV-TEST-001"
            self.docstatus = 1 # Assume submitted
            self.posting_date = datetime.now().date()
            self.due_date = datetime.now().date() + timedelta(days=30)
            self.outstanding_amount = 1500.0
            self.currency = "INR"
            self.company = "Test Company"
            self.customer = "Test Customer"
            self.transaction_date = datetime.now().date()
            self.creation = datetime.now()
            self.is_submitted = MagicMock(return_value=(self.docstatus == 1))
            self.reference_doctype = "Sales Invoice" # Example reference
            self.reference_name = "SINV-00001" # Example reference
            self.company = "Test Company"

# Helper function to create a mock SalesInvoice document
def create_mock_sales_invoice(docstatus=1, outstanding_amount=1500.0, posting_date=None, due_date=None, is_submitted=True):
    mock_si = SalesInvoice()
    mock_si.docstatus = docstatus
    mock_si.outstanding_amount = outstanding_amount
    mock_si.posting_date = posting_date or datetime.now().date()
    mock_si.due_date = due_date or (mock_si.posting_date + timedelta(days=30))
    mock_si.currency = "INR"
    mock_si.company = "Test Company"
    mock_si.customer = "Test Customer"
    mock_si.transaction_date = mock_si.posting_date
    mock_si.creation = datetime.now()
    mock_si.is_submitted = MagicMock(return_value=is_submitted)
    mock_si.reference_doctype = "Sales Invoice"
    mock_si.reference_name = "SINV-00001"
    mock_si.name = "SI-TEST-PROJ-001"
    return mock_si


class TestSalesInvoiceCashFlowProjection(unittest.TestCase):

    def setUp(self):
        """Set up test environment"""
        self.mock_frappe = MockFrappe()
        # Patch global frappe object for tests
        self.patcher_frappe = patch('erpnext.accounts.doctype.sales_invoice.sales_invoice.frappe', self.mock_frappe)
        self.mock_frappe_obj = self.patcher_frappe.start()

        # Patch CashFlowForecaster to use our mock
        self.patcher_forecaster = patch('erpnext.accounts.doctype.sales_invoice.sales_invoice.CashFlowForecaster', MockCashFlowForecaster)
        self.MockCashFlowForecaster_cls = self.patcher_forecaster.start()

        # Mock pandas DataFrame to_dict method for assertions
        pd.DataFrame.to_dict = MockFrappe.mock_to_dict

    def tearDown(self):
        """Stop patches"""
        self.patcher_frappe.stop()
        self.patcher_forecaster.stop()

    def test_generate_cash_flow_projection_submitted_invoice(self):
        """
        Test generate_cash_flow_projection on a submitted invoice (Happy Path).
        """
        mock_si = create_mock_sales_invoice(docstatus=1, outstanding_amount=1500.0, is_submitted=True)
        
        # Patch the forecaster's methods to control their return values
        mock_forecaster_instance = MagicMock()
        mock_forecaster_instance.fetch_financial_data.return_value = pd.DataFrame({
            'Date': pd.to_datetime(['2023-01-01']), 'Type': ['AR_Invoice'], 'Amount': [1000.0], 'ReferenceDoc': ['SINV-OLD-001']
        })
        
        # Mock the projection output
        mock_projection_df = pd.DataFrame({
            'Date': pd.to_datetime(['2023-01-02', '2023-01-03']),
            'Projected_Amount': [2500.0, 2600.0]
        })
        mock_forecaster_instance.generate_projection.return_value = mock_projection_df

        # Patch the CashFlowForecaster class to return our mock instance
        with patch.object(self.MockCashFlowForecaster_cls, '__init__', return_value=None) as mock_init:
             mock_forecaster_obj = self.MockCashFlowForecaster_cls()
             mock_init.assert_called_once()
             
             mock_forecaster_obj.fetch_financial_data.return_value = mock_forecaster_instance.fetch_financial_data.return_value
             mock_forecaster_obj.generate_projection.return_value = mock_projection_df
             
             # Call the method under test
             projection_data = mock_si.generate_cash_flow_projection(forecast_days=2)

        # Assertions
        self.assertIsInstance(projection_data, list)
        self.assertEqual(len(projection_data), 2)
        self.assertEqual(projection_data[0]['Date'], '2023-01-02') # Check mocked date
        self.assertEqual(projection_data[0]['Projected_Amount'], 2500.0) # Check mocked amount
        self.assertEqual(projection_data[1]['Date'], '2023-01-03')
        self.assertEqual(projection_data[1]['Projected_Amount'], 2600.0)
        
        # Verify that the forecaster's methods were called with expected arguments
        mock_forecaster_obj.fetch_financial_data.assert_called_once()
        mock_forecaster_obj.generate_projection.assert_called_once()
        # The call to generate_projection should include historical data + current invoice data
        # Checking the exact combined DataFrame is complex due to dynamic date/amount,
        # but we can verify the arguments passed if needed or rely on the mocked output.

    def test_generate_cash_flow_projection_unsubmitted_invoice(self):
        """
        Test generate_cash_flow_projection on an unsubmitted invoice (Error Case).
        """
        mock_si = create_mock_sales_invoice(docstatus=0, is_submitted=False) # Simulate unsubmitted
        
        # Expecting frappe.throw to be called
        with self.assertRaisesRegex(Exception, "Sales Invoice must be submitted"):
            mock_si.generate_cash_flow_projection()

    def test_generate_cash_flow_projection_no_historical_data(self):
        """
        Test generate_cash_flow_projection when historical data fetch returns empty.
        Edge Case.
        """
        mock_si = create_mock_sales_invoice(docstatus=1, outstanding_amount=500.0, is_submitted=True)
        
        mock_forecaster_instance = MagicMock()
        mock_forecaster_instance.fetch_financial_data.return_value = pd.DataFrame(columns=['Date', 'Type', 'Amount', 'ReferenceDoc']) # Empty DataFrame
        
        mock_projection_df = pd.DataFrame({'Date': pd.to_datetime([]), 'Projected_Amount': []})
        mock_forecaster_instance.generate_projection.return_value = mock_projection_df

        with patch.object(self.MockCashFlowForecaster_cls, '__init__', return_value=None) as mock_init:
            mock_forecaster_obj = self.MockCashFlowForecaster_cls()
            mock_forecaster_obj.fetch_financial_data.return_value = mock_forecaster_instance.fetch_financial_data.return_value
            mock_forecaster_obj.generate_projection.return_value = mock_projection_df
            
            projection_data = mock_si.generate_cash_flow_projection(forecast_days=5)

        self.assertEqual(projection_data, []) # Expect empty list for empty projection
        mock_forecaster_obj.fetch_financial_data.assert_called_once()
        mock_forecaster_obj.generate_projection.assert_called_once()

    def test_get_sales_invoice_data_for_forecasting(self):
        """
        Test the helper method get_sales_invoice_data_for_forecasting.
        Happy Path.
        """
        mock_si = create_mock_sales_invoice(
            outstanding_amount=2000.0,
            posting_date=datetime(2023, 10, 20).date(),
            due_date=datetime(2023, 11, 19).date()
        )
        
        data = mock_si.get_sales_invoice_data_for_forecasting()
        
        self.assertIsInstance(data, dict)
        self.assertEqual(data['posting_date'], datetime(2023, 10, 20).date())
        self.assertEqual(data['due_date'], datetime(2023, 11, 19).date())
        self.assertEqual(data['outstanding_amount'], 2000.0)
        self.assertEqual(data['currency'], "INR")
        self.assertEqual(data['company'], "Test Company")
        self.assertEqual(data['customer'], "Test Customer")
        self.assertEqual(data['reference_doc'], "Sales Invoice:SI-TEST-PROJ-001")


if __name__ == '__main__':
    unittest.main()
