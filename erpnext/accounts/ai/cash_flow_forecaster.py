import pandas as pd

class CashFlowForecaster:
    def __init__(self):
        pass

    def fetch_financial_data(self):
        """
        Fetches historical data from Accounts Receivable, Accounts Payable,
        and bank transactions.
        Returns:
            pd.DataFrame: DataFrame containing combined financial data.
        """
        # Placeholder for data fetching logic.
        # This will involve querying ERPNext's database for relevant doctypes.
        print("Fetching financial data...")
        # Example: Fetching dummy data
        data = {
            'Date': pd.to_datetime(['2023-01-01', '2023-01-05', '2023-01-10', '2023-01-15', '2023-01-20']),
            'Type': ['AR', 'AP', 'Bank', 'AR', 'AP'],
            'Amount': [1000, -500, 2000, 1500, -700]
        }
        return pd.DataFrame(data)

    def generate_projection(self, historical_data: pd.DataFrame, forecast_period_days: int = 30) -> pd.DataFrame:
        """
        Generates a cash flow projection for a specified period.
        Args:
            historical_data (pd.DataFrame): DataFrame with historical financial data.
            forecast_period_days (int): Number of days to forecast.
        Returns:
            pd.DataFrame: DataFrame containing projected cash flow.
        """
        print(f"Generating projection for {forecast_period_days} days...")
        # Placeholder for projection logic
        # This would involve time series forecasting models, trend analysis, etc.
        last_date = historical_data['Date'].max()
        projection_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=forecast_period_days, freq='D')
        
        # Simple linear extrapolation for demonstration
        if not historical_data.empty:
            # Calculate average daily change if possible
            if len(historical_data) > 1:
                avg_daily_change = historical_data.set_index('Date')['Amount'].diff().mean()
            else:
                avg_daily_change = historical_data['Amount'].iloc[0] / len(historical_data) if len(historical_data) > 0 else 0
            
            projection_amounts = [historical_data['Amount'].sum() + (i + 1) * avg_daily_change for i in range(forecast_period_days)]
        else:
            projection_amounts = [0] * forecast_period_days

        projection_df = pd.DataFrame({
            'Date': projection_dates,
            'Projected_Amount': projection_amounts
        })
        return projection_df

    def run_scenario(self, historical_data: pd.DataFrame, scenario_params: dict, forecast_period_days: int = 30) -> pd.DataFrame:
        """
        Runs a cash flow projection with user-defined scenario parameters.
        Args:
            historical_data (pd.DataFrame): DataFrame with historical financial data.
            scenario_params (dict): Dictionary of scenario assumptions (e.g., {'increase_sales': 0.1, 'delay_payments': 7}).
            forecast_period_days (int): Number of days to forecast.
        Returns:
            pd.DataFrame: DataFrame containing projected cash flow for the scenario.
        """
        print(f"Running scenario with parameters: {scenario_params}")
        # Placeholder for scenario modeling logic
        # This would adjust the 'historical_data' or projection logic based on scenario_params
        
        # For simplicity, let's just simulate an adjustment to the final projected amount
        current_projection = self.generate_projection(historical_data.copy(), forecast_period_days)
        
        if 'increase_sales' in scenario_params:
            current_projection['Projected_Amount'] *= (1 + scenario_params['increase_sales'])
        if 'delay_payments' in scenario_params:
            # This is a very simplistic representation; actual payment delay would need more complex handling.
            # Here, we'll just adjust the overall projection as a demonstration.
            current_projection['Projected_Amount'] -= scenario_params['delay_payments'] * 50 # Assuming an average payment amount
            
        current_projection['Scenario'] = str(scenario_params) # Add scenario as a column
        return current_projection

