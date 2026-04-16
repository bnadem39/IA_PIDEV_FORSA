"""
Data Loader Module
Handles loading and validation of the fraud detection dataset
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

from config import DATASET_PATH, FEATURE_COLUMNS, TARGET_COLUMN, ID_COLUMN

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataLoader:
    """
    Responsible for loading and validating the fraud detection dataset
    """
    
    def __init__(self, data_path: Optional[Path] = None):
        """
        Initialize DataLoader
        
        Args:
            data_path: Path to the JSON dataset file. If None, uses default from config.
        """
        self.data_path = data_path if data_path else DATASET_PATH
    
    def load_data(self) -> pd.DataFrame:
        """
        Load dataset from JSON file
        
        Returns:
            pandas DataFrame with all client records
            
        Raises:
            FileNotFoundError: If dataset file doesn't exist
            ValueError: If dataset is invalid
        """
        if not self.data_path.exists():
            raise FileNotFoundError(f"Dataset not found at: {self.data_path}")
        
        logger.info(f"Loading dataset from: {self.data_path}")
        
        with open(self.data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        df = pd.DataFrame(data)
        
        logger.info(f"Loaded {len(df)} records")
        
        # Validate dataset
        self._validate_data(df)
        
        return df
    
    def _validate_data(self, df: pd.DataFrame) -> None:
        """
        Validate that dataset contains all required columns
        
        Args:
            df: DataFrame to validate
            
        Raises:
            ValueError: If required columns are missing
        """
        required_columns = [ID_COLUMN] + FEATURE_COLUMNS + [TARGET_COLUMN]
        missing_columns = set(required_columns) - set(df.columns)
        
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")
        
        # Check for missing values in features
        missing_values = df[FEATURE_COLUMNS].isnull().sum()
        if missing_values.sum() > 0:
            logger.warning(f"Found missing values:\n{missing_values[missing_values > 0]}")
        
        # Check target column values
        unique_labels = df[TARGET_COLUMN].unique()
        if not set(unique_labels).issubset({0, 1}):
            raise ValueError(f"Target column must contain only 0 and 1, found: {unique_labels}")
        
        logger.info("✓ Data validation passed")
    
    def get_train_test_split(self, df: pd.DataFrame, test_size: float = 0.2, 
                            random_state: int = 42) -> Dict[str, pd.DataFrame]:
        """
        Split data into training and testing sets
        
        Args:
            df: DataFrame to split
            test_size: Proportion of data for testing
            random_state: Random seed for reproducibility
        
        Returns:
            Dictionary with 'train' and 'test' DataFrames
        """
        from sklearn.model_selection import train_test_split
        
        train_df, test_df = train_test_split(
            df, 
            test_size=test_size, 
            random_state=random_state,
            stratify=df[TARGET_COLUMN]  # Maintain class distribution
        )
        
        logger.info(f"Train set: {len(train_df)} samples")
        logger.info(f"Test set: {len(test_df)} samples")
        
        return {
            'train': train_df,
            'test': test_df
        }
    
    def get_features_and_target(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Separate features from target variable
        
        Args:
            df: DataFrame containing both features and target
        
        Returns:
            Dictionary with 'X' (features) and 'y' (target)
        """
        X = df[FEATURE_COLUMNS].copy()
        y = df[TARGET_COLUMN].copy()
        
        return {'X': X, 'y': y}
    
    def load_single_client(self, client_data: Dict) -> pd.DataFrame:
        """
        Convert single client dictionary to DataFrame for prediction
        
        Args:
            client_data: Dictionary containing client features
        
        Returns:
            DataFrame with single row
        """
        # Ensure all required features are present
        for feature in FEATURE_COLUMNS:
            if feature not in client_data:
                raise ValueError(f"Missing required feature: {feature}")
        
        # Create DataFrame with features in correct order
        client_df = pd.DataFrame([{
            feature: client_data[feature] 
            for feature in FEATURE_COLUMNS
        }])
        
        return client_df


def load_dataset() -> pd.DataFrame:
    """
    Convenience function to load dataset
    
    Returns:
        DataFrame with full dataset
    """
    loader = DataLoader()
    return loader.load_data()


if __name__ == "__main__":
    # Test data loading
    loader = DataLoader()
    df = loader.load_data()
    
    print("\n" + "="*60)
    print("Dataset Overview")
    print("="*60)
    print(f"\nShape: {df.shape}")
    print(f"\nColumns: {list(df.columns)}")
    print(f"\nFirst 3 records:\n{df.head(3)}")
    print(f"\nClass distribution:\n{df[TARGET_COLUMN].value_counts()}")
    print(f"\nClass distribution (%):\n{df[TARGET_COLUMN].value_counts(normalize=True) * 100}")
