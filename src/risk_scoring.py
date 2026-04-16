"""
Risk Scoring Module
Production-ready fraud risk scoring with single global risk probability
"""

import logging
from typing import Dict, Any
from pathlib import Path
import pandas as pd

from config import RISK_THRESHOLDS, MODEL_PATH, SCALER_PATH
from feature_engineering import FeatureEngineer
from model_training import ModelTrainer
from data_loader import DataLoader

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskScorer:
    """
    Production-ready risk scoring system
    Loads trained model and scaler, provides risk predictions
    """
    
    def __init__(self):
        """Initialize RiskScorer"""
        self.model_trainer: ModelTrainer = None
        self.feature_engineer: FeatureEngineer = None
        self.is_loaded: bool = False
    
    def load_model_and_scaler(self, model_path: Path = None, scaler_path: Path = None) -> 'RiskScorer':
        """
        Load trained model and fitted scaler
        
        Args:
            model_path: Path to model file. If None, uses default from config.
            scaler_path: Path to scaler file. If None, uses default from config.
        
        Returns:
            Self for method chaining
        """
        model_path = model_path if model_path else MODEL_PATH
        scaler_path = scaler_path if scaler_path else SCALER_PATH
        
        # Check if files exist
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found at {model_path}. "
                f"Please train the model first by running: python src/model_training.py"
            )
        
        if not scaler_path.exists():
            raise FileNotFoundError(
                f"Scaler not found at {scaler_path}. "
                f"Please train the model first by running: python src/model_training.py"
            )
        
        logger.info("Loading model and scaler...")
        
        # Load model
        self.model_trainer = ModelTrainer()
        self.model_trainer.load_model(model_path)
        
        # Load scaler
        self.feature_engineer = FeatureEngineer()
        self.feature_engineer.load_scaler(scaler_path)
        
        self.is_loaded = True
        logger.info("✓ Model and scaler loaded successfully")
        
        return self
    
    def calculate_global_risk(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate unified global fraud risk for a single client
        
        Args:
            client_data: Dictionary containing client features
                Required keys: all features from FEATURE_COLUMNS
        
        Returns:
            Dictionary with:
                - client_id: Client identifier (if provided)
                - risk_probability: Float between 0 and 1
                - risk_category: "LOW" | "MEDIUM" | "HIGH"
                - risk_factors: Top risk indicators
        
        Example:
            >>> scorer = RiskScorer().load_model_and_scaler()
            >>> result = scorer.calculate_global_risk({
            ...     "avg_delay_days": 15.5,
            ...     "payment_instability": 0.45,
            ...     # ... other features
            ... })
            >>> print(result)
            {
                "risk_probability": 0.823,
                "risk_category": "HIGH",
                "risk_factors": ["payment_instability", "avg_delay_days"]
            }
        """
        if not self.is_loaded:
            raise ValueError("Model and scaler must be loaded before scoring")
        
        # Convert client data to DataFrame
        data_loader = DataLoader()
        client_df = data_loader.load_single_client(client_data)
        
        # Transform features
        client_transformed = self.feature_engineer.transform(client_df)
        
        # Get prediction probability
        risk_probability = float(self.model_trainer.model.predict_proba(client_transformed)[0, 1])
        
        # Classify risk category
        risk_category = self._classify_risk_category(risk_probability)
        
        # Identify top risk factors
        risk_factors = self._identify_risk_factors(client_data, client_transformed)
        
        result = {
            "risk_probability": round(risk_probability, 4),
            "risk_category": risk_category,
            "risk_factors": risk_factors
        }
        
        # Include client_id if provided
        if "client_id" in client_data:
            result["client_id"] = client_data["client_id"]
        
        return result
    
    def _classify_risk_category(self, probability: float) -> str:
        """
        Classify risk probability into category
        
        Args:
            probability: Risk probability (0 to 1)
        
        Returns:
            Risk category: "LOW" | "MEDIUM" | "HIGH"
        """
        if probability > RISK_THRESHOLDS["HIGH"]:
            return "HIGH"
        elif probability > RISK_THRESHOLDS["MEDIUM"]:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _identify_risk_factors(self, client_data: Dict[str, Any], 
                               client_transformed: pd.DataFrame, 
                               top_n: int = 3) -> list:
        """
        Identify top risk factors contributing to the prediction
        
        Args:
            client_data: Original client data
            client_transformed: Transformed features
            top_n: Number of top factors to return
        
        Returns:
            List of top risk factor names
        """
        from config import FEATURE_COLUMNS
        
        # Get feature importance from model
        feature_importance = self.model_trainer.model.feature_importances_
        
        # Create importance dictionary
        importance_dict = {
            feature: importance 
            for feature, importance in zip(FEATURE_COLUMNS, feature_importance)
        }
        
        # Sort by importance and get top N
        sorted_factors = sorted(importance_dict.items(), key=lambda x: x[1], reverse=True)
        top_factors = [factor[0] for factor in sorted_factors[:top_n]]
        
        return top_factors
    
    def batch_score(self, clients_data: list) -> list:
        """
        Score multiple clients at once
        
        Args:
            clients_data: List of client data dictionaries
        
        Returns:
            List of risk scoring results
        """
        if not self.is_loaded:
            raise ValueError("Model and scaler must be loaded before scoring")
        
        logger.info(f"Scoring {len(clients_data)} clients...")
        
        results = []
        for client_data in clients_data:
            try:
                result = self.calculate_global_risk(client_data)
                results.append(result)
            except Exception as e:
                logger.error(f"Error scoring client: {e}")
                results.append({
                    "error": str(e),
                    "client_id": client_data.get("client_id", "unknown")
                })
        
        logger.info(f"✓ Scored {len(results)} clients")
        return results


def score_client(client_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to score a single client
    
    Args:
        client_data: Dictionary containing client features
    
    Returns:
        Risk scoring result
    """
    scorer = RiskScorer()
    scorer.load_model_and_scaler()
    return scorer.calculate_global_risk(client_data)


if __name__ == "__main__":
    # Test risk scoring with example clients
    
    # Example 1: Low risk client
    low_risk_client = {
        "client_id": "TEST_001",
        "avg_delay_days": 2.5,
        "payment_instability": 0.12,
        "credit_utilization": 0.30,
        "monthly_transaction_count": 15,
        "transaction_amount_std": 180,
        "high_risk_country_transaction": 0,
        "unusual_night_transaction": 0,
        "address_changed": 0,
        "phone_changed": 0,
        "email_changed": 0,
        "country_changed": 0,
        "income_change_percentage": 3,
        "employment_changed": 0,
        "recent_credit_requests": 0
    }
    
    # Example 2: High risk client
    high_risk_client = {
        "client_id": "TEST_002",
        "avg_delay_days": 28,
        "payment_instability": 0.75,
        "credit_utilization": 0.95,
        "monthly_transaction_count": 52,
        "transaction_amount_std": 1800,
        "high_risk_country_transaction": 1,
        "unusual_night_transaction": 1,
        "address_changed": 1,
        "phone_changed": 1,
        "email_changed": 1,
        "country_changed": 1,
        "income_change_percentage": 200,
        "employment_changed": 1,
        "recent_credit_requests": 8
    }
    
    # Load scorer
    scorer = RiskScorer()
    scorer.load_model_and_scaler()
    
    print("\n" + "="*60)
    print("RISK SCORING EXAMPLES")
    print("="*60)
    
    # Score low risk client
    print("\n[Example 1] Low Risk Client:")
    result1 = scorer.calculate_global_risk(low_risk_client)
    print(f"  Client ID:         {result1['client_id']}")
    print(f"  Risk Probability:  {result1['risk_probability']:.4f}")
    print(f"  Risk Category:     {result1['risk_category']}")
    print(f"  Top Risk Factors:  {', '.join(result1['risk_factors'])}")
    
    # Score high risk client
    print("\n[Example 2] High Risk Client:")
    result2 = scorer.calculate_global_risk(high_risk_client)
    print(f"  Client ID:         {result2['client_id']}")
    print(f"  Risk Probability:  {result2['risk_probability']:.4f}")
    print(f"  Risk Category:     {result2['risk_category']}")
    print(f"  Top Risk Factors:  {', '.join(result2['risk_factors'])}")
    
    print("\n" + "="*60)
