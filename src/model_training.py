"""
Model Training Module
Trains the unified global fraud detection model
"""

import logging
import pickle
from pathlib import Path
from typing import Optional, Dict, Any
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from config import (
    MODEL_PARAMS,
    TEST_SIZE,
    RANDOM_STATE,
    MODEL_PATH
)
from data_loader import DataLoader
from feature_engineering import FeatureEngineer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelTrainer:
    """
    Responsible for training the fraud detection model
    """
    
    def __init__(self, model_params: Optional[Dict[str, Any]] = None):
        """
        Initialize ModelTrainer
        
        Args:
            model_params: Model hyperparameters. If None, uses default from config.
        """
        self.model_params = model_params if model_params else MODEL_PARAMS
        self.model: Optional[RandomForestClassifier] = None
        self.feature_engineer: Optional[FeatureEngineer] = None
        self.is_trained: bool = False
    
    def train(self, X_train: pd.DataFrame, y_train: pd.Series) -> 'ModelTrainer':
        """
        Train the fraud detection model
        
        Args:
            X_train: Training features (already transformed)
            y_train: Training labels
        
        Returns:
            Self for method chaining
        """
        logger.info("Training RandomForest model...")
        logger.info(f"Training samples: {len(X_train)}")
        logger.info(f"Features: {X_train.shape[1]}")
        logger.info(f"Model parameters: {self.model_params}")
        
        # Initialize and train model
        self.model = RandomForestClassifier(**self.model_params)
        self.model.fit(X_train, y_train)
        
        self.is_trained = True
        logger.info("✓ Model training completed")
        
        return self
    
    def get_feature_importance(self, feature_names: list) -> pd.DataFrame:
        """
        Get feature importance from trained model
        
        Args:
            feature_names: List of feature names
        
        Returns:
            DataFrame with features and their importance scores
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before getting feature importance")
        
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        return importance_df
    
    def save_model(self, path: Optional[Path] = None) -> None:
        """
        Save trained model to disk
        
        Args:
            path: Path to save model. If None, uses default from config.
        """
        if not self.is_trained:
            raise ValueError("Cannot save untrained model")
        
        save_path = path if path else MODEL_PATH
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(save_path, 'wb') as f:
            pickle.dump(self.model, f)
        
        logger.info(f"✓ Model saved to: {save_path}")
    
    def load_model(self, path: Optional[Path] = None) -> 'ModelTrainer':
        """
        Load trained model from disk
        
        Args:
            path: Path to load model from. If None, uses default from config.
        
        Returns:
            Self for method chaining
        """
        load_path = path if path else MODEL_PATH
        
        if not load_path.exists():
            raise FileNotFoundError(f"Model not found at: {load_path}")
        
        with open(load_path, 'rb') as f:
            self.model = pickle.load(f)
        
        self.is_trained = True
        logger.info(f"✓ Model loaded from: {load_path}")
        return self


def train_model_pipeline() -> Dict[str, Any]:
    """
    Complete training pipeline
    
    Returns:
        Dictionary containing model, feature_engineer, and split data
    """
    logger.info("="*60)
    logger.info("Starting Model Training Pipeline")
    logger.info("="*60)
    
    # Step 1: Load data
    logger.info("\n[1/5] Loading dataset...")
    data_loader = DataLoader()
    df = data_loader.load_data()
    
    # Step 2: Split data
    logger.info("\n[2/5] Splitting data...")
    split_data = data_loader.get_train_test_split(df, test_size=TEST_SIZE, random_state=RANDOM_STATE)
    train_df = split_data['train']
    test_df = split_data['test']
    
    # Step 3: Feature engineering
    logger.info("\n[3/5] Engineering features...")
    feature_engineer = FeatureEngineer()
    
    # Fit on training data
    train_features = data_loader.get_features_and_target(train_df)
    X_train_raw = train_features['X']
    y_train = train_features['y']
    
    X_train = feature_engineer.fit_transform(X_train_raw)
    
    # Transform test data
    test_features = data_loader.get_features_and_target(test_df)
    X_test_raw = test_features['X']
    y_test = test_features['y']
    
    X_test = feature_engineer.transform(X_test_raw)
    
    # Save scaler
    feature_engineer.save_scaler()
    
    # Step 4: Train model
    logger.info("\n[4/5] Training model...")
    trainer = ModelTrainer()
    trainer.train(X_train, y_train)
    
    # Step 5: Save model
    logger.info("\n[5/5] Saving model...")
    trainer.save_model()
    
    logger.info("\n" + "="*60)
    logger.info("Training Pipeline Completed Successfully")
    logger.info("="*60)
    
    return {
        'trainer': trainer,
        'feature_engineer': feature_engineer,
        'X_train': X_train,
        'y_train': y_train,
        'X_test': X_test,
        'y_test': y_test
    }


if __name__ == "__main__":
    # Train model
    results = train_model_pipeline()
    
    # Display feature importance
    from config import FEATURE_COLUMNS
    
    print("\n" + "="*60)
    print("Feature Importance")
    print("="*60)
    importance_df = results['trainer'].get_feature_importance(FEATURE_COLUMNS)
    print("\n", importance_df.to_string(index=False))
