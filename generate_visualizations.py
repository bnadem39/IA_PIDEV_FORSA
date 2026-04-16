"""
Visualization Generator for Fraud Detection System
Creates comprehensive visual outputs for model performance and data analysis
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, roc_curve, roc_auc_score
import warnings
warnings.filterwarnings('ignore')

from data_loader import DataLoader
from feature_engineering import FeatureEngineer
from model_training import ModelTrainer
from config import FEATURE_COLUMNS, TARGET_COLUMN, TEST_SIZE, RANDOM_STATE

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 11

print("="*70)
print("🎨 FRAUD DETECTION SYSTEM - VISUAL OUTPUT GENERATOR")
print("="*70)

# Load data
print("\n[1/8] Loading dataset...")
data_loader = DataLoader()
df = data_loader.load_data()

# Split data
print("[2/8] Splitting data...")
split_data = data_loader.get_train_test_split(df, test_size=TEST_SIZE, random_state=RANDOM_STATE)
train_df = split_data['train']
test_df = split_data['test']

# Feature engineering
print("[3/8] Engineering features...")
feature_engineer = FeatureEngineer()

train_features = data_loader.get_features_and_target(train_df)
X_train_raw = train_features['X']
y_train = train_features['y']
X_train = feature_engineer.fit_transform(X_train_raw)

test_features = data_loader.get_features_and_target(test_df)
X_test_raw = test_features['X']
y_test = test_features['y']
X_test = feature_engineer.transform(X_test_raw)

# Load trained model
print("[4/8] Loading trained model...")
trainer = ModelTrainer()
trainer.load_model()

# Get predictions
print("[5/8] Generating predictions...")
y_pred = trainer.model.predict(X_test)
y_pred_proba = trainer.model.predict_proba(X_test)[:, 1]

# ============================================================
# VISUALIZATION 1: Confusion Matrix
# ============================================================
print("[6/8] Creating Confusion Matrix...")
fig, ax = plt.subplots(figsize=(10, 8))
cm = confusion_matrix(y_test, y_pred)
sns.heatmap(cm, annot=True, fmt='d', cmap='RdYlGn_r', cbar=True,
            xticklabels=['Legitimate', 'Fraudulent'],
            yticklabels=['Legitimate', 'Fraudulent'],
            ax=ax, annot_kws={'size': 20})

# Add percentages
for i in range(2):
    for j in range(2):
        percentage = cm[i, j] / cm[i].sum() * 100
        ax.text(j + 0.5, i + 0.7, f'({percentage:.1f}%)', 
                ha='center', va='center', fontsize=12, color='gray')

plt.title('Confusion Matrix - Fraud Detection Model', fontsize=16, fontweight='bold', pad=20)
plt.ylabel('Actual Class', fontsize=14, fontweight='bold')
plt.xlabel('Predicted Class', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('visualizations_confusion_matrix.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: visualizations_confusion_matrix.png")
plt.close()

# ============================================================
# VISUALIZATION 2: ROC Curve
# ============================================================
print("[6/8] Creating ROC Curve...")
fig, ax = plt.subplots(figsize=(10, 8))
fpr, tpr, thresholds = roc_curve(y_test, y_pred_proba)
roc_auc = roc_auc_score(y_test, y_pred_proba)

plt.plot(fpr, tpr, color='#2E86AB', linewidth=3, label=f'Model (AUC = {roc_auc:.4f})')
plt.plot([0, 1], [0, 1], color='#A23B72', linestyle='--', linewidth=2, label='Random Classifier')
plt.fill_between(fpr, tpr, alpha=0.3, color='#2E86AB')

plt.xlim([0.0, 1.0])
plt.ylim([0.0, 1.05])
plt.xlabel('False Positive Rate', fontsize=14, fontweight='bold')
plt.ylabel('True Positive Rate (Recall)', fontsize=14, fontweight='bold')
plt.title('ROC Curve - Fraud Detection Performance', fontsize=16, fontweight='bold', pad=20)
plt.legend(loc="lower right", fontsize=12, frameon=True, shadow=True)
plt.grid(alpha=0.4, linestyle='--')
plt.tight_layout()
plt.savefig('visualizations_roc_curve.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: visualizations_roc_curve.png")
plt.close()

# ============================================================
# VISUALIZATION 3: Feature Importance
# ============================================================
print("[6/8] Creating Feature Importance Chart...")
importance_df = trainer.get_feature_importance(FEATURE_COLUMNS)
top_n = 13  # All features

fig, ax = plt.subplots(figsize=(12, 10))
colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(importance_df)))
bars = plt.barh(range(len(importance_df)), importance_df['importance'], color=colors)

# Add value labels
for i, (idx, row) in enumerate(importance_df.iterrows()):
    plt.text(row['importance'] + 0.005, i, f"{row['importance']:.3f}", 
             va='center', fontweight='bold', fontsize=10)

plt.yticks(range(len(importance_df)), importance_df['feature'], fontsize=11)
plt.xlabel('Importance Score', fontsize=14, fontweight='bold')
plt.title('Feature Importance - Global Risk Model', fontsize=16, fontweight='bold', pad=20)
plt.gca().invert_yaxis()
plt.grid(axis='x', alpha=0.3, linestyle='--')
plt.tight_layout()
plt.savefig('visualizations_feature_importance.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: visualizations_feature_importance.png")
plt.close()

# ============================================================
# VISUALIZATION 4: Risk Distribution
# ============================================================
print("[7/8] Creating Risk Distribution...")
fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# Plot 4.1: Risk Probability Distribution by Class
ax = axes[0, 0]
legitimate_proba = y_pred_proba[y_test == 0]
fraud_proba = y_pred_proba[y_test == 1]

ax.hist(legitimate_proba, bins=30, alpha=0.7, color='#06D6A0', label='Legitimate', edgecolor='black')
ax.hist(fraud_proba, bins=30, alpha=0.7, color='#EF476F', label='Fraudulent', edgecolor='black')
ax.axvline(x=0.40, color='orange', linestyle='--', linewidth=2, label='Medium Threshold')
ax.axvline(x=0.75, color='red', linestyle='--', linewidth=2, label='High Threshold')
ax.set_xlabel('Risk Probability', fontsize=12, fontweight='bold')
ax.set_ylabel('Frequency', fontsize=12, fontweight='bold')
ax.set_title('Risk Probability Distribution', fontsize=14, fontweight='bold')
ax.legend(fontsize=10)
ax.grid(alpha=0.3)

# Plot 4.2: Risk Categories Distribution
ax = axes[0, 1]
risk_categories = []
for prob in y_pred_proba:
    if prob > 0.75:
        risk_categories.append('HIGH')
    elif prob > 0.40:
        risk_categories.append('MEDIUM')
    else:
        risk_categories.append('LOW')

risk_counts = pd.Series(risk_categories).value_counts()
colors_cat = ['#06D6A0', '#FFD166', '#EF476F']
wedges, texts, autotexts = ax.pie(risk_counts.values, labels=risk_counts.index, 
                                    autopct='%1.1f%%', colors=colors_cat,
                                    startangle=90, textprops={'fontsize': 12, 'fontweight': 'bold'})
ax.set_title('Risk Category Distribution', fontsize=14, fontweight='bold')

# Plot 4.3: Top 3 Features Correlation with Fraud
ax = axes[1, 0]
top_3_features = importance_df.head(3)['feature'].tolist()
fraud_means = []
legit_means = []

for feature in top_3_features:
    fraud_means.append(X_test_raw[feature][y_test == 1].mean())
    legit_means.append(X_test_raw[feature][y_test == 0].mean())

x = np.arange(len(top_3_features))
width = 0.35

bars1 = ax.bar(x - width/2, legit_means, width, label='Legitimate', color='#06D6A0', edgecolor='black')
bars2 = ax.bar(x + width/2, fraud_means, width, label='Fraudulent', color='#EF476F', edgecolor='black')

ax.set_xlabel('Feature', fontsize=12, fontweight='bold')
ax.set_ylabel('Average Value', fontsize=12, fontweight='bold')
ax.set_title('Top 3 Features: Legitimate vs Fraudulent', fontsize=14, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels([f.replace('_', '\n') for f in top_3_features], fontsize=9)
ax.legend(fontsize=10)
ax.grid(alpha=0.3, axis='y')

# Plot 4.4: Model Performance Metrics
ax = axes[1, 1]
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

metrics = {
    'Accuracy': accuracy_score(y_test, y_pred),
    'Precision': precision_score(y_test, y_pred),
    'Recall': recall_score(y_test, y_pred),
    'F1-Score': f1_score(y_test, y_pred),
    'ROC-AUC': roc_auc
}

bars = ax.barh(list(metrics.keys()), list(metrics.values()), 
               color=['#2E86AB', '#A23B72', '#F18F01', '#C73E1D', '#06D6A0'],
               edgecolor='black', linewidth=1.5)

# Add value labels
for i, (metric, value) in enumerate(metrics.items()):
    ax.text(value + 0.01, i, f'{value:.4f}', va='center', fontweight='bold', fontsize=11)

ax.set_xlim([0, 1.1])
ax.set_xlabel('Score', fontsize=12, fontweight='bold')
ax.set_title('Model Performance Metrics', fontsize=14, fontweight='bold')
ax.grid(alpha=0.3, axis='x')

plt.tight_layout()
plt.savefig('visualizations_risk_analysis.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: visualizations_risk_analysis.png")
plt.close()

# ============================================================
# VISUALIZATION 5: Feature Correlation Heatmap
# ============================================================
print("[8/8] Creating Feature Correlation Heatmap...")
fig, ax = plt.subplots(figsize=(14, 12))

# Calculate correlation matrix
correlation_matrix = X_test_raw.corr()

# Create heatmap
sns.heatmap(correlation_matrix, annot=True, fmt='.2f', cmap='coolwarm', 
            center=0, square=True, linewidths=1, cbar_kws={"shrink": 0.8},
            ax=ax, vmin=-1, vmax=1)

plt.title('Feature Correlation Matrix', fontsize=16, fontweight='bold', pad=20)
plt.tight_layout()
plt.savefig('visualizations_correlation_matrix.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: visualizations_correlation_matrix.png")
plt.close()

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "="*70)
print("✅ ALL VISUALIZATIONS GENERATED SUCCESSFULLY!")
print("="*70)
print("\n📊 Generated Files:")
print("   1. visualizations_confusion_matrix.png")
print("   2. visualizations_roc_curve.png")
print("   3. visualizations_feature_importance.png")
print("   4. visualizations_risk_analysis.png (4 subplots)")
print("   5. visualizations_correlation_matrix.png")
print("\n💡 These visualizations show:")
print("   • Model classification performance")
print("   • ROC curve and AUC score")
print("   • Feature importance rankings")
print("   • Risk distribution across categories")
print("   • Feature correlations")
print("\n" + "="*70)
