"""
Evaluation Module
Evaluates model performance with comprehensive metrics
"""

import logging
from typing import Dict, Any
import pandas as pd
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
    roc_curve
)
import matplotlib.pyplot as plt
import seaborn as sns

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelEvaluator:
    """
    Responsible for evaluating model performance
    """
    
    def __init__(self, model):
        """
        Initialize ModelEvaluator
        
        Args:
            model: Trained model with predict and predict_proba methods
        """
        self.model = model
    
    def evaluate(self, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
        """
        Comprehensive evaluation of model performance
        
        Args:
            X_test: Test features
            y_test: True labels
        
        Returns:
            Dictionary containing all evaluation metrics
        """
        logger.info("Evaluating model performance...")
        
        # Get predictions
        y_pred = self.model.predict(X_test)
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        
        # Calculate metrics
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred),
            'recall': recall_score(y_test, y_pred),
            'f1_score': f1_score(y_test, y_pred),
            'roc_auc': roc_auc_score(y_test, y_pred_proba),
            'confusion_matrix': confusion_matrix(y_test, y_pred),
            'classification_report': classification_report(y_test, y_pred, target_names=['Legitimate', 'Fraudulent'])
        }
        
        logger.info("✓ Evaluation completed")
        
        return metrics
    
    def print_metrics(self, metrics: Dict[str, Any]) -> None:
        """
        Print evaluation metrics in a formatted way
        
        Args:
            metrics: Dictionary containing evaluation metrics
        """
        print("\n" + "="*60)
        print("MODEL EVALUATION RESULTS")
        print("="*60)
        
        print(f"\n📊 Overall Performance:")
        print(f"  Accuracy:  {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
        print(f"  ROC-AUC:   {metrics['roc_auc']:.4f}")
        
        print(f"\n🎯 Fraud Detection Performance:")
        print(f"  Precision: {metrics['precision']:.4f} (of predicted frauds, {metrics['precision']*100:.1f}% are correct)")
        print(f"  Recall:    {metrics['recall']:.4f} (catches {metrics['recall']*100:.1f}% of actual frauds)")
        print(f"  F1-Score:  {metrics['f1_score']:.4f} (harmonic mean of precision & recall)")
        
        print(f"\n📋 Confusion Matrix:")
        cm = metrics['confusion_matrix']
        print(f"                 Predicted")
        print(f"               Legit  Fraud")
        print(f"  Actual Legit  {cm[0][0]:5d}  {cm[0][1]:5d}")
        print(f"         Fraud  {cm[1][0]:5d}  {cm[1][1]:5d}")
        
        print(f"\n📈 Detailed Classification Report:")
        print(metrics['classification_report'])
        
        # Calculate additional insights
        tn, fp, fn, tp = cm.ravel()
        false_positive_rate = fp / (fp + tn) if (fp + tn) > 0 else 0
        false_negative_rate = fn / (fn + tp) if (fn + tp) > 0 else 0
        
        print(f"\n⚠️  Error Analysis:")
        print(f"  False Positives: {fp} ({false_positive_rate*100:.2f}% of legitimate cases)")
        print(f"  False Negatives: {fn} ({false_negative_rate*100:.2f}% of fraud cases)")
        
        print("\n" + "="*60)
    
    def plot_confusion_matrix(self, metrics: Dict[str, Any], save_path: str = None) -> None:
        """
        Plot confusion matrix as heatmap
        
        Args:
            metrics: Dictionary containing evaluation metrics
            save_path: Optional path to save the plot
        """
        cm = metrics['confusion_matrix']
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                   xticklabels=['Legitimate', 'Fraudulent'],
                   yticklabels=['Legitimate', 'Fraudulent'])
        plt.title('Confusion Matrix', fontsize=14, fontweight='bold')
        plt.ylabel('Actual', fontsize=12)
        plt.xlabel('Predicted', fontsize=12)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"✓ Confusion matrix saved to: {save_path}")
        else:
            plt.show()
        
        plt.close()
    
    def plot_roc_curve(self, X_test: pd.DataFrame, y_test: pd.Series, save_path: str = None) -> None:
        """
        Plot ROC curve
        
        Args:
            X_test: Test features
            y_test: True labels
            save_path: Optional path to save the plot
        """
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        fpr, tpr, thresholds = roc_curve(y_test, y_pred_proba)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc:.4f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--', label='Random Classifier')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate', fontsize=12)
        plt.ylabel('True Positive Rate', fontsize=12)
        plt.title('ROC Curve - Fraud Detection Model', fontsize=14, fontweight='bold')
        plt.legend(loc="lower right")
        plt.grid(alpha=0.3)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"✓ ROC curve saved to: {save_path}")
        else:
            plt.show()
        
        plt.close()
    
    def plot_feature_importance(self, feature_importance_df: pd.DataFrame, 
                               top_n: int = 10, save_path: str = None) -> None:
        """
        Plot feature importance
        
        Args:
            feature_importance_df: DataFrame with 'feature' and 'importance' columns
            top_n: Number of top features to display
            save_path: Optional path to save the plot
        """
        top_features = feature_importance_df.head(top_n)
        
        plt.figure(figsize=(10, 6))
        plt.barh(range(len(top_features)), top_features['importance'], color='steelblue')
        plt.yticks(range(len(top_features)), top_features['feature'])
        plt.xlabel('Importance', fontsize=12)
        plt.title(f'Top {top_n} Feature Importance', fontsize=14, fontweight='bold')
        plt.gca().invert_yaxis()
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"✓ Feature importance plot saved to: {save_path}")
        else:
            plt.show()
        
        plt.close()


def evaluate_model(model, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
    """
    Convenience function to evaluate model
    
    Args:
        model: Trained model
        X_test: Test features
        y_test: True labels
    
    Returns:
        Dictionary containing evaluation metrics
    """
    evaluator = ModelEvaluator(model)
    metrics = evaluator.evaluate(X_test, y_test)
    evaluator.print_metrics(metrics)
    return metrics


if __name__ == "__main__":
    # This will be run after model training
    from model_training import train_model_pipeline
    from config import MODELS_DIR
    
    logger.info("Training and evaluating model...")
    
    # Train model
    results = train_model_pipeline()
    
    # Evaluate model
    evaluator = ModelEvaluator(results['trainer'].model)
    metrics = evaluator.evaluate(results['X_test'], results['y_test'])
    evaluator.print_metrics(metrics)
    
    # Plot visualizations
    print("\nGenerating visualizations...")
    evaluator.plot_confusion_matrix(metrics, save_path=str(MODELS_DIR / 'confusion_matrix.png'))
    evaluator.plot_roc_curve(results['X_test'], results['y_test'], save_path=str(MODELS_DIR / 'roc_curve.png'))
    
    # Feature importance
    from config import FEATURE_COLUMNS
    importance_df = results['trainer'].get_feature_importance(FEATURE_COLUMNS)
    evaluator.plot_feature_importance(importance_df, save_path=str(MODELS_DIR / 'feature_importance.png'))
    
    print("\n✓ All visualizations saved to models/ directory")
