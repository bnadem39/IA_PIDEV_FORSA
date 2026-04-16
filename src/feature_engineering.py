"""
Feature Engineering Module
Transforms raw features for training and inference
Reusable for both model training and real-time predictions
"""

import logging
import pickle
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler

from config import (
    FEATURE_COLUMNS,
    FEATURES_TO_NORMALIZE,
    BINARY_FEATURES,
    SCALER_PATH
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeatureEngineer:
    """
    Responsible for feature transformation and preprocessing
    """
    
    def __init__(self):
        """Initialize FeatureEngineer"""
        self.scaler: Optional[StandardScaler] = None
        self.is_fitted: bool = False
    
    def fit(self, df: pd.DataFrame) -> 'FeatureEngineer':
        """
        Fit the feature engineering pipeline on training data
        
        Args:
            df: Training DataFrame
        
        Returns:
            Self for method chaining
        """
        logger.info("Fitting feature engineering pipeline...")
        
        # Fit scaler on continuous features
        self.scaler = StandardScaler()
        self.scaler.fit(df[FEATURES_TO_NORMALIZE])
        self.is_fitted = True
        
        logger.info("✓ Feature engineering pipeline fitted")
        return self
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform features (for training or inference)
        
        Args:
            df: DataFrame with raw features
        
        Returns:
            DataFrame with transformed features
        """
        if not self.is_fitted:
            raise ValueError("FeatureEngineer must be fitted before transform")
        
        # Create copy to avoid modifying original
        df_transformed = df.copy()
        
        # Handle missing values
        df_transformed = self._handle_missing_values(df_transformed)
        
        # Normalize continuous features
        df_transformed = self._normalize_features(df_transformed)
        
        # Ensure correct feature order
        df_transformed = df_transformed[FEATURE_COLUMNS]
        
        return df_transformed
    
    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Fit and transform in one step
        
        Args:
            df: Training DataFrame
        
        Returns:
            DataFrame with transformed features
        """
        self.fit(df)
        return self.transform(df)
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle missing values in features
        
        Strategy:
        - Numerical features: fill with median
        - Binary features: fill with 0 (most common)
        
        Args:
            df: DataFrame with potential missing values
        
        Returns:
            DataFrame with missing values handled
        """
        df_clean = df.copy()
        
        # Fill missing continuous features with median
        for feature in FEATURES_TO_NORMALIZE:
            if feature in df_clean.columns and df_clean[feature].isnull().any():
                median_value = df_clean[feature].median()
                df_clean[feature].fillna(median_value, inplace=True)
                logger.info(f"Filled missing values in '{feature}' with median: {median_value:.2f}")
        
        # Fill missing binary features with 0
        for feature in BINARY_FEATURES:
            if feature in df_clean.columns and df_clean[feature].isnull().any():
                df_clean[feature].fillna(0, inplace=True)
                logger.info(f"Filled missing values in '{feature}' with 0")
        
        return df_clean
    
    def _normalize_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize continuous features using StandardScaler
        
        Args:
            df: DataFrame with features to normalize
        
        Returns:
            DataFrame with normalized features
        """
        df_normalized = df.copy()
        
        # Normalize continuous features
        df_normalized[FEATURES_TO_NORMALIZE] = self.scaler.transform(
            df_normalized[FEATURES_TO_NORMALIZE]
        )
        
        return df_normalized
    
    def save_scaler(self, path: Optional[Path] = None) -> None:
        """
        Save fitted scaler to disk
        
        Args:
            path: Path to save scaler. If None, uses default from config.
        """
        if not self.is_fitted:
            raise ValueError("Cannot save unfitted scaler")
        
        save_path = path if path else SCALER_PATH
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(save_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        logger.info(f"✓ Scaler saved to: {save_path}")
    
    def load_scaler(self, path: Optional[Path] = None) -> 'FeatureEngineer':
        """
        Load fitted scaler from disk
        
        Args:
            path: Path to load scaler from. If None, uses default from config.
        
        Returns:
            Self for method chaining
        """
        load_path = path if path else SCALER_PATH
        
        if not load_path.exists():
            raise FileNotFoundError(f"Scaler not found at: {load_path}")
        
        with open(load_path, 'rb') as f:
            self.scaler = pickle.load(f)
        
        self.is_fitted = True
        logger.info(f"✓ Scaler loaded from: {load_path}")
        return self
    
    def get_feature_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get descriptive statistics for features
        
        Args:
            df: DataFrame with features
        
        Returns:
            DataFrame with statistics
        """
        stats = df[FEATURE_COLUMNS].describe()
        return stats


def create_feature_engineer() -> FeatureEngineer:
    """
    Factory function to create FeatureEngineer instance
    
    Returns:
        FeatureEngineer instance
    """
    return FeatureEngineer()


if __name__ == "__main__":
    # Test feature engineering
    from data_loader import load_dataset
    
    logger.info("Testing feature engineering pipeline...")
    
    # Load data
    df = load_dataset()
    
    # Create feature engineer
    engineer = create_feature_engineer()
    
    # Fit and transform
    df_transformed = engineer.fit_transform(df)
    
    print("\n" + "="*60)
    print("Feature Engineering Test")
    print("="*60)
    print(f"\nOriginal shape: {df.shape}")
    print(f"Transformed shape: {df_transformed.shape}")
    print(f"\nOriginal features (first 3 rows):\n{df[FEATURE_COLUMNS].head(3)}")
    print(f"\nTransformed features (first 3 rows):\n{df_transformed.head(3)}")
    print(f"\nFeature statistics:\n{engineer.get_feature_statistics(df_transformed)}")
    
    # Save scaler
    engineer.save_scaler()
    print(f"\n✓ Scaler saved successfully")
