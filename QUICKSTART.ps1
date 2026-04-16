# ====================================================================
# QUICK START GUIDE — FRAUD DETECTION SYSTEM
# ====================================================================
# 
# This file provides step-by-step commands to set up and run the
# fraud detection system from scratch.
#
# ====================================================================

# --------------------------------------------------------------------
# STEP 1: SETUP ENVIRONMENT
# --------------------------------------------------------------------

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment (PowerShell)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1

# Or activate (Command Prompt)
# venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt

# --------------------------------------------------------------------
# STEP 2: GENERATE DATA (Already done, but can regenerate)
# --------------------------------------------------------------------

py generate_data.py

# Output: data/synthetic_dataset.json (3000 records)

# --------------------------------------------------------------------
# STEP 3: TRAIN MODEL
# --------------------------------------------------------------------

cd src
py model_training.py

# Output:
# - models/global_risk_model.pkl
# - models/scaler.pkl
# - Feature importance report

# --------------------------------------------------------------------
# STEP 4: EVALUATE MODEL (Optional but recommended)
# --------------------------------------------------------------------

py evaluation.py

# Output:
# - Performance metrics (Accuracy, Precision, Recall, F1, ROC-AUC)
# - Confusion matrix
# - Visualizations saved to models/

# --------------------------------------------------------------------
# STEP 5: TEST RISK SCORING (Optional)
# --------------------------------------------------------------------

py risk_scoring.py

# Output: Example predictions for low/high risk clients

# --------------------------------------------------------------------
# STEP 6: START API SERVER
# --------------------------------------------------------------------

cd ../api
py app.py

# Server starts at: http://localhost:8000
# Interactive docs: http://localhost:8000/docs

# --------------------------------------------------------------------
# STEP 7: TEST API (In a separate terminal)
# --------------------------------------------------------------------

# Open new terminal, navigate to project, activate venv
cd C:\Users\htc12\Desktop\projet
.\venv\Scripts\Activate.ps1

# Run API tests
py test_api.py

# Or test manually in browser:
# http://localhost:8000/docs

# --------------------------------------------------------------------
# QUICK TEST WITH CURL (Optional)
# --------------------------------------------------------------------

# Test health endpoint
curl http://localhost:8000/health

# Test prediction (example)
# curl -X POST "http://localhost:8000/predict" `
#   -H "Content-Type: application/json" `
#   -d '{
#     "client_id": "TEST_001",
#     "avg_delay_days": 15.5,
#     "payment_instability": 0.45,
#     "credit_utilization": 0.78,
#     "monthly_transaction_count": 32,
#     "transaction_amount_std": 850.0,
#     "high_risk_country_transaction": 1,
#     "unusual_night_transaction": 1,
#     "address_changed": 1,
#     "phone_changed": 0,
#     "email_changed": 1,
#     "country_changed": 0,
#     "income_change_percentage": 75.0,
#     "employment_changed": 0
#   }'

# --------------------------------------------------------------------
# TROUBLESHOOTING
# --------------------------------------------------------------------

# If you get "execution of scripts is disabled" error:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# If you get "python not found" error:
# Use 'py' instead of 'python'

# If API doesn't start:
# Make sure port 8000 is not already in use
# Check that model files exist in models/ directory

# If model training fails:
# Ensure all dependencies are installed: pip install -r requirements.txt
# Check that data file exists: data/synthetic_dataset.json

# ====================================================================
# PROJECT STRUCTURE REMINDER
# ====================================================================
#
# fraud_detection_project/
# │
# ├── data/
# │   └── synthetic_dataset.json       # Dataset
# │
# ├── models/
# │   ├── global_risk_model.pkl        # Trained model
# │   └── scaler.pkl                   # Feature scaler
# │
# ├── src/
# │   ├── config.py                    # Configuration
# │   ├── data_loader.py               # Data loading
# │   ├── feature_engineering.py       # Feature processing
# │   ├── model_training.py            # Training pipeline
# │   ├── evaluation.py                # Model evaluation
# │   └── risk_scoring.py              # Risk scoring
# │
# ├── api/
# │   └── app.py                       # FastAPI application
# │
# ├── generate_data.py                 # Data generation
# ├── test_api.py                      # API testing
# ├── requirements.txt                 # Dependencies
# └── README.md                        # Documentation
#
# ====================================================================
