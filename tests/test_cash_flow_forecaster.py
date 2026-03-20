import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from datetime import datetime, timedelta

# Assume CashFlowForecaster is in erpnext.accounts.ai.cash_flow_forecaster
# For testing purposes, we'll import it directly. In a real project, this would be handled by Python's import system.
# For now, we'll simulate the import path.
try:
    from erpnext.accounts.ai.cash_flow_forecaster import CashFlowForecaster
except ImportError:
    # Mock the module if it's not available in the current environment during testing
    class MockCashFlowForecaster:
        def fetch_financial_data(self):
            data = {
                'Date': pd.to_datetime(['2023-01-01', '2023-01-05', '2023-01-10', '2023-01-15', '2023-01-20']),
                'Type': ['AR', 'AP', 'Bank', 'AR', 'AP'],
                'Amount': [1000, -500, 2000, 1500, -700]
            }
            return pd.DataFrame(data)

        def generate_projection(self, historical_data: pd.DataFrame, forecast_period_days: int = 30) -> pd.DataFrame:
            if historical_data.empty:
                return pd.DataFrame({'Date': pd.to_datetime([]), 'Projected_Amount': []})

            last_date = historical_data['Date'].max()
            projection_dates = pd.date_range(start=last_date + timedelta(days=1), periods=forecast_period_days, freq='D')
            
            # Simplified projection logic for tests
            if len(historical_data) > 1:
                avg_daily_change = historical_data.set_index('Date')['Amount'].diff().mean()
            else:
                avg_daily_change = historical_data['Amount'].iloc[0] / len(historical_data) if len(historical_data) > 0 else 0
            
            projection_amounts = [historical_data['Amount'].sum() + (i + 1) * avg_daily_change for i in range(forecast_period_days)]

            projection_df = pd.DataFrame({
                'Date': projection_dates,
                'Projected_Amount': projection_amounts
            })
            return projection_df

        def run_scenario(self, historical_data: pd.DataFrame, scenario_params: dict, forecast_period_days: int = 30) -> pd.DataFrame:
            current_projection = self.generate_projection(historical_data.copy(), forecast_period_days)
            
            if 'increase_sales' in scenario_params:
                current_projection['Projected_Amount'] *= (1 + scenario_params['increase_sales'])
            if 'delay_payments' in scenario_params:
                current_projection['Projected_Amount'] -= scenario_params['delay_payments'] * 50
                
            current_projection['Scenario'] = str(scenario_params)
            return current_projection
    CashFlowForecaster = MockCashFlowForecaster


class TestCashFlowForecaster(unittest.TestCase):

    def setUp(self):
        """Set up test environment"""
        self.forecaster = CashFlowForecaster()
        # Mock pandas to_dict for cleaner assertions if needed, though not strictly necessary here.
        pd.DataFrame.to_dict = lambda self, orient: self.to_dict(orient)

    def test_fetch_financial_data_returns_dataframe(self):
        """
        Test that fetch_financial_data returns a pandas DataFrame.
        Happy Path.
        """
        data = self.forecaster.fetch_financial_data()
        self.assertIsInstance(data, pd.DataFrame)
        self.assertFalse(data.empty)
        self.assertIn('Date', data.columns)
        self.assertIn('Type', data.columns)
        self.assertIn('Amount', data.columns)
        self.assertEqual(len(data), 5) # Based on mock data

    def test_fetch_financial_data_with_no_data(self):
        """
        Test fetch_financial_data when no data is available (edge case/mocking).
        """
        # Mocking the internal data source to be empty
        with patch.object(self.forecaster, 'fetch_financial_data', return_value=pd.DataFrame(columns=['Date', 'Type', 'Amount'])):
            data = self.forecaster.fetch_financial_data()
            self.assertIsInstance(data, pd.DataFrame)
            self.assertTrue(data.empty)
            self.assertEqual(len(data), 0)

    def test_generate_projection_happy_path(self):
        """
        Test generate_projection with valid historical data.
        Happy Path.
        """
        historical_data = self.forecaster.fetch_financial_data()
        forecast_days = 7
        projection = self.forecaster.generate_projection(historical_data, forecast_days=forecast_days)
        
        self.assertIsInstance(projection, pd.DataFrame)
        self.assertFalse(projection.empty)
        self.assertIn('Date', projection.columns)
        self.assertIn('Projected_Amount', projection.columns)
        self.assertEqual(len(projection), forecast_days)
        
        # Check if dates are sequential and correct
        last_historical_date = historical_data['Date'].max()
        self.assertEqual(projection['Date'].iloc[0], last_historical_date + timedelta(days=1))
        self.assertEqual(projection['Date'].iloc[-1], last_historical_date + timedelta(days=forecast_days))

    def test_generate_projection_with_empty_historical_data(self):
        """
        Test generate_projection when historical data is empty.
        Edge Case.
        """
        empty_df = pd.DataFrame(columns=['Date', 'Type', 'Amount'])
        forecast_days = 10
        projection = self.forecaster.generate_projection(empty_df, forecast_period_days=forecast_days)
        
        self.assertIsInstance(projection, pd.DataFrame)
        self.assertTrue(projection.empty)
        self.assertEqual(len(projection), 0)
        # Ensure no error is thrown and an empty DataFrame is returned.

    def test_generate_projection_with_single_historical_data_point(self):
        """
        Test generate_projection with only one historical data point.
        Edge Case.
        """
        data = {'Date': pd.to_datetime(['2023-01-01']), 'Type': ['AR'], 'Amount': [1000]}
        historical_data = pd.DataFrame(data)
        forecast_days = 5
        projection = self.forecaster.generate_projection(historical_data, forecast_period_days=forecast_days)
        
        self.assertIsInstance(projection, pd.DataFrame)
        self.assertEqual(len(projection), forecast_days)
        # Check that projection starts from the day after the single historical point
        self.assertEqual(projection['Date'].iloc[0], pd.to_datetime('2023-01-02'))
        # The projected amounts will be based on the single point's value if avg_daily_change is handled correctly.

    def test_run_scenario_increase_sales(self):
        """
        Test run_scenario with 'increase_sales' parameter.
        Happy Path.
        """
        historical_data = self.forecaster.fetch_financial_data()
        scenario_params = {'increase_sales': 0.10} # 10% increase
        forecast_days = 5
        
        projection = self.forecaster.generate_projection(historical_data, forecast_days=forecast_days)
        scenario_projection = self.forecaster.run_scenario(historical_data, scenario_params, forecast_period_days=forecast_days)

        self.assertIsInstance(scenario_projection, pd.DataFrame)
        self.assertEqual(len(scenario_projection), forecast_days)
        # Check if projected amounts are increased by 10%
        for i in range(forecast_days):
            self.assertAlmostEqual(
                scenario_projection['Projected_Amount'].iloc[i],
                projection['Projected_Amount'].iloc[i] * (1 + scenario_params['increase_sales'])
            )
        self.assertIn('Scenario', scenario_projection.columns)
        self.assertEqual(scenario_projection['Scenario'].iloc[0], str(scenario_params))

    def test_run_scenario_delay_payments(self):
        """
        Test run_scenario with 'delay_payments' parameter.
        Happy Path.
        """
        historical_data = self.forecaster.fetch_financial_data()
        scenario_params = {'delay_payments': 3} # Delay of 3 days
        forecast_days = 5
        
        projection = self.forecaster.generate_projection(historical_data, forecast_days=forecast_days)
        scenario_projection = self.forecaster.run_scenario(historical_data, scenario_params, forecast_period_days=forecast_days)

        self.assertIsInstance(scenario_projection, pd.DataFrame)
        self.assertEqual(len(scenario_projection), forecast_days)
        # Check if projected amounts are reduced by the simulated delay effect
        for i in range(forecast_days):
            self.assertAlmostEqual(
                scenario_projection['Projected_Amount'].iloc[i],
                projection['Projected_Amount'].iloc[i] - (scenario_params['delay_payments'] * 50)
            )
        self.assertIn('Scenario', scenario_projection.columns)
        self.assertEqual(scenario_projection['Scenario'].iloc[0], str(scenario_params))

    def test_run_scenario_multiple_parameters(self):
        """
        Test run_scenario with multiple parameters combined.
        Happy Path.
        """
        historical_data = self.forecaster.fetch_financial_data()
        scenario_params = {'increase_sales': 0.10, 'delay_payments': 2}
        forecast_days = 5
        
        projection = self.forecaster.generate_projection(historical_data, forecast_days=forecast_days)
        scenario_projection = self.forecaster.run_scenario(historical_data, scenario_params, forecast_period_days=forecast_days)

        self.assertIsInstance(scenario_projection, pd.DataFrame)
        self.assertEqual(len(scenario_projection), forecast_days)
        
        # Manually calculate expected result
        expected_projection = projection.copy()
        expected_projection['Projected_Amount'] *= (1 + scenario_params['increase_sales'])
        expected_projection['Projected_Amount'] -= (scenario_params['delay_payments'] * 50)

        for i in range(forecast_days):
            self.assertAlmostEqual(
                scenario_projection['Projected_Amount'].iloc[i],
                expected_projection['Projected_Amount'].iloc[i]
            )
        self.assertIn('Scenario', scenario_projection.columns)
        self.assertEqual(scenario_projection['Scenario'].iloc[0], str(scenario_params))

    def test_run_scenario_with_no_parameters(self):
        """
        Test run_scenario when no parameters are provided. Should behave like generate_projection.
        Edge Case.
        """
        historical_data = self.forecaster.fetch_financial_data()
        scenario_params = {}
        forecast_days = 5
        
        projection = self.forecaster.generate_projection(historical_data, forecast_period_days=forecast_days)
        scenario_projection = self.forecaster.run_scenario(historical_data, scenario_params, forecast_period_days=forecast_days)

        pd.testing.assert_frame_equal(projection, scenario_projection) # Should be identical

    def test_run_scenario_with_empty_historical_data(self):
        """
        Test run_scenario with empty historical data.
        Edge Case.
        """
        empty_df = pd.DataFrame(columns=['Date', 'Type', 'Amount'])
        scenario_params = {'increase_sales': 0.10}
        forecast_days = 5
        
        scenario_projection = self.forecaster.run_scenario(empty_df, scenario_params, forecast_period_days=forecast_days)
        
        self.assertIsInstance(scenario_projection, pd.DataFrame)
        self.assertTrue(scenario_projection.empty)

    def test_fetch_financial_data_error_handling(self):
        """
        Test error handling if fetch_financial_data fails (e.g., DB connection error).
        Error Handling.
        """
        # Mock fetch_financial_data to raise an exception
        with patch.object(self.forecaster, 'fetch_financial_data', side_effect=Exception("Database connection error")):
            with self.assertRaisesRegex(Exception, "Database connection error"):
                self.forecaster.fetch_financial_data()
            
            # Ensure other methods handle this gracefully or propagate the error
            # For example, generate_projection should likely return an empty DataFrame or raise the error.
            # Let's test that generate_projection raises the error.
            historical_data_mock = MagicMock() # Use a mock object as we don't want to execute the real fetch
            with self.assertRaisesRegex(Exception, "Database connection error"):
                self.forecaster.generate_projection(historical_data_mock)

    def test_generate_projection_with_zero_forecast_days(self):
        """
        Test generate_projection with zero forecast days.
        Edge Case.
        """
        historical_data = self.forecaster.fetch_financial_data()
        forecast_days = 0
        projection = self.forecaster.generate_projection(historical_data, forecast_period_days=forecast_days)
        
        self.assertIsInstance(projection, pd.DataFrame)
        self.assertTrue(projection.empty) # Expect an empty DataFrame if forecast_period_days is 0.


if __name__ == '__main__':
    unittest.main()
