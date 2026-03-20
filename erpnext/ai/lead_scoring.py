import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import joblib
import frappe
import os

# Define the path for the model and scaler
MODEL_DIR = "erpnext/ai/models"
MODEL_PATH = os.path.join(MODEL_DIR, "lead_scoring_model.joblib")
SCALER_PATH = os.path.join(MODEL_DIR, "lead_scoring_scaler.joblib")

# Ensure model directory exists
os.makedirs(MODEL_DIR, exist_ok=True)

def fetch_lead_data(lead_name: str) -> pd.DataFrame | None:
    """
    Fetches lead data and related engagement activities from ERPNext.
    For now, it fetches basic lead attributes.
    In a real-world scenario, this would include communication history,
    website interactions, etc.
    """
    lead_doc = frappe.get_doc("Lead", lead_name)
    
    # Fetch related communications (emails, calls, etc.)
    communications = frappe.get_all(
        "Communication",
        filters={"reference_doctype": "Lead", "reference_name": lead_name},
        fields=["communication_type", "creation", "status", "subject"],
        order_by="creation DESC"
    )
    
    # Fetch CRM Notes
    crm_notes = frappe.get_all(
        "CRM Note",
        filters={"reference_doctype": "Lead", "reference_name": lead_name},
        fields=["note", "creation"],
        order_by="creation DESC"
    )

    # Basic data for scoring
    data = {
        "lead_name": [lead_doc.lead_name],
        "status": [lead_doc.status],
        "source": [lead_doc.source], # Assuming 'source' is a relevant field
        "industry": [lead_doc.industry],
        "lead_owner": [lead_doc.lead_owner],
        "created_on": [lead_doc.creation],
        "email_id": [lead_doc.email_id],
        "mobile_no": [lead_doc.mobile_no],
        "qualification_status": [lead_doc.qualification_status],
        "no_of_communications": [len(communications)],
        "no_of_notes": [len(crm_notes)],
        # Add more features as needed, e.g., lead age, specific engagement counts
    }
    
    df = pd.DataFrame(data)
    
    # Feature Engineering (example)
    if df["created_on"].iloc[0]:
        df["lead_age_days"] = (pd.Timestamp.now() - df["created_on"].iloc[0]).days
    else:
        df["lead_age_days"] = 0 # Default if creation date is missing

    # Convert categorical features to numerical (one-hot encoding for simplicity)
    # This should ideally be done during training as well, using the same encoder
    # For simplicity here, we will do a basic encoding. In a real model, fit_transform would be used.
    # Here we just use categories that are likely to exist or be added.
    # IMPORTANT: These categories must match those used during model training.
    
    # Status encoding
    df['status_Open'] = (df['status'] == 'Open').astype(int)
    df['status_Replied'] = (df['status'] == 'Replied').astype(int)
    df['status_Opportunity'] = (df['status'] == 'Opportunity').astype(int)
    df['status_Converted'] = (df['status'] == 'Converted').astype(int)
    
    # Qualification status encoding
    df['qualification_status_Qualified'] = (df['qualification_status'] == 'Qualified').astype(int)
    df['qualification_status_In_Process'] = (df['qualification_status'] == 'In Process').astype(int)
    
    # Placeholder for other categorical features (source, industry, lead_owner)
    # In a real scenario, these would be properly one-hot encoded based on training data
    df['source_other'] = 1 
    df['industry_other'] = 1 
    df['lead_owner_other'] = 1 

    # Drop original categorical columns and specific placeholders not meant for the model
    df = df.drop(columns=["lead_name", "created_on", "email_id", "mobile_no", "status", "qualification_status", "source", "industry", "lead_owner"], errors='ignore')

    # Ensure all expected features are present, filling missing with 0
    # This list must match the features used during model training
    expected_features = [
        "lead_age_days", "no_of_communications", "no_of_notes",
        "status_Open", "status_Replied", "status_Opportunity", "status_Converted", # Encoded status features
        "qualification_status_Qualified", "qualification_status_In_Process", # Encoded qualification features
        "source_other", "industry_other", "lead_owner_other" # Encoded categorical features
    ]

    for feature in expected_features:
        if feature not in df.columns:
            df[feature] = 0
    
    # Select only the features expected by the model, in the correct order
    df = df[expected_features]
    
    # Handle potential NaNs introduced by operations if any
    df = df.fillna(0)

    return df

def train_lead_scoring_model():
    """
    Trains a simple lead scoring model.
    In a real application, this would be run periodically on a larger dataset.
    For this example, we create a dummy dataset.
    """
    frappe.msgprint("Starting lead scoring model training. This may take a while.")

    # Dummy data for training (replace with actual historical lead data)
    # Features should match those in fetch_lead_data
    data = {
        'lead_age_days': [10, 5, 30, 15, 40, 20, 1, 50, 60, 25],
        'no_of_communications': [2, 3, 5, 1, 8, 4, 0, 10, 12, 6],
        'no_of_notes': [1, 2, 3, 0, 4, 2, 0, 5, 6, 3],
        'status_Open': [1, 1, 0, 1, 0, 1, 1, 0, 0, 1],
        'status_Replied': [0, 0, 1, 0, 1, 0, 0, 1, 1, 0],
        'status_Opportunity': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        'status_Converted': [0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        'qualification_status_Qualified': [0, 0, 1, 0, 1, 0, 0, 0, 0, 1],
        'qualification_status_In_Process': [1, 1, 0, 1, 0, 1, 0, 0, 0, 0],
        'source_other': [1, 1, 1, 1, 1, 1, 1, 1, 1, 1], # Placeholder
        'industry_other': [1, 1, 1, 1, 1, 1, 1, 1, 1, 1], # Placeholder
        'lead_owner_other': [1, 1, 1, 1, 1, 1, 1, 1, 1, 1], # Placeholder
        'score': [65, 70, 80, 50, 90, 75, 40, 85, 95, 88] # Target variable
    }
    
    dummy_df = pd.DataFrame(data)
    
    X = dummy_df.drop(columns=['score'])
    y = dummy_df['score']
    
    # Scale features
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Train a simple model (e.g., Linear Regression for demonstration)
    # In a real scenario, you'd use more complex models like RandomForestRegressor, XGBoost, etc.
    model = None
    if os.path.exists(MODEL_PATH):
        try:
            model = joblib.load(MODEL_PATH)
            frappe.msgprint("Existing lead scoring model found and loaded.")
        except Exception as e:
            frappe.log_error("Error loading existing model", str(e))
            model = None # Ensure model is None if loading fails

    if model is None:
        from sklearn.linear_model import LinearRegression
        model = LinearRegression()
        model.fit(X_scaled, y)
        
        try:
            joblib.dump(model, MODEL_PATH)
            joblib.dump(scaler, SCALER_PATH)
            frappe.msgprint("Lead scoring model trained and saved.")
        except Exception as e:
            frappe.log_error("Error saving model or scaler", str(e))
            return False # Indicate training failed if saving fails
    
    return True

def load_model_and_scaler():
    """Loads the trained model and scaler."""
    model = None
    scaler = None
    if os.path.exists(MODEL_PATH):
        try:
            model = joblib.load(MODEL_PATH)
        except Exception as e:
            frappe.log_error("Failed to load model", str(e))
    if os.path.exists(SCALER_PATH):
        try:
            scaler = joblib.load(SCALER_PATH)
        except Exception as e:
            frappe.log_error("Failed to load scaler", str(e))
    return model, scaler

def score_lead(lead_name: str) -> float | None:
    """
    Scores a single lead using the trained model.
    Returns the score or None if scoring fails.
    """
    model, scaler = load_model_and_scaler()
    
    if not model or not scaler:
        frappe.log_error("Lead Scoring Failed", "Model or scaler not found. Please train the model first.")
        return None

    df = fetch_lead_data(lead_name)
    
    if df is None or df.empty:
        frappe.log_error("Lead Scoring Failed", f"Could not fetch data for lead: {lead_name}")
        return None

    try:
        # Ensure the dataframe columns match the order expected by the scaler and model
        # This is CRITICAL. The features must be in the exact same order as during training.
        expected_features = [
            'lead_age_days', 'no_of_communications', 'no_of_notes',
            'status_Open', 'status_Replied', 'status_Opportunity', 'status_Converted',
            'qualification_status_Qualified', 'qualification_status_In_Process',
            'source_other', 'industry_other', 'lead_owner_other'
        ]
        
        # Reindex df to ensure correct column order and fill missing with 0
        df = df.reindex(columns=expected_features, fill_value=0)

        scaled_features = scaler.transform(df)
        score = model.predict(scaled_features)[0]
        
        # Ensure score is within a reasonable range (e.g., 0-100)
        return max(0.0, min(100.0, float(score)))
    
    except Exception as e:
        frappe.log_error(f"Error scoring lead {lead_name}", str(e))
        return None

@frappe.whitelist()
def calculate_and_update_lead_score(lead_name: str):
    """
    Calculates the lead score and updates the Lead document.
    This function can be called via a server script or a button action.
    """
    # Ensure model is trained before scoring
    if not ensure_model_trained():
        frappe.msgprint("Model training failed. Cannot calculate score.")
        return

    score = score_lead(lead_name)
    if score is not None:
        try:
            lead_doc = frappe.get_doc("Lead", lead_name)
            # Check if 'lead_score' field exists, if not, log an error
            if hasattr(lead_doc, 'lead_score'):
                lead_doc.lead_score = score
                lead_doc.save(ignore_permissions=True)
                frappe.msgprint(f"Lead score for {lead_name} updated to {score:.2f}")
            else:
                frappe.log_error(f"Lead document {lead_name} does not have a 'lead_score' field.")
        except Exception as e:
            frappe.log_error(f"Failed to update lead score for {lead_name}", str(e))
    else:
        frappe.msgprint(f"Failed to calculate score for lead {lead_name}.")

# Helper to trigger training if model doesn't exist
def ensure_model_trained():
    """Checks if the model exists and trains it if not."""
    if not os.path.exists(MODEL_PATH) or not os.path.exists(SCALER_PATH):
        return train_lead_scoring_model()
    return True
