"""
Synthetic Fraud Detection Dataset Generator
Generates 3000+ realistic client records with correlated features
"""

import json
import random
import numpy as np
from typing import List, Dict

random.seed(42)
np.random.seed(42)

def generate_legitimate_client() -> Dict:
    """Generate a legitimate (non-fraudulent) client profile"""
    return {
        "avg_delay_days": abs(np.random.normal(2, 3)),  # Low delay
        "payment_instability": abs(np.random.normal(0.15, 0.1)),  # Stable payments
        "credit_utilization": abs(np.random.normal(0.35, 0.15)),  # Moderate utilization
        "monthly_transaction_count": int(abs(np.random.normal(15, 5))),  # Normal activity
        "transaction_amount_std": abs(np.random.normal(200, 100)),  # Low variance
        "high_risk_country_transaction": 1 if random.random() < 0.05 else 0,  # Rare
        "unusual_night_transaction": 1 if random.random() < 0.08 else 0,  # Rare
        "address_changed": 1 if random.random() < 0.10 else 0,  # Rare
        "phone_changed": 1 if random.random() < 0.12 else 0,  # Rare
        "email_changed": 1 if random.random() < 0.15 else 0,  # Occasional
        "country_changed": 1 if random.random() < 0.03 else 0,  # Very rare
        "income_change_percentage": abs(np.random.normal(5, 10)),  # Small changes
        "employment_changed": 1 if random.random() < 0.08 else 0,  # Rare
        "recent_credit_requests": max(0, int(np.random.normal(1, 1))),  # 0-2 requests
        "label": 0
    }

def generate_fraudulent_client() -> Dict:
    """Generate a fraudulent client profile with correlated risk indicators"""
    # Fraudsters have multiple correlated risk signals
    risk_level = random.choice(['medium', 'high'])
    
    if risk_level == 'high':
        return {
            "avg_delay_days": abs(np.random.normal(25, 10)),  # High delay
            "payment_instability": abs(np.random.normal(0.65, 0.15)),  # Very unstable
            "credit_utilization": abs(np.random.normal(0.85, 0.10)),  # Maxed out
            "monthly_transaction_count": int(abs(np.random.normal(45, 15))),  # High activity
            "transaction_amount_std": abs(np.random.normal(1500, 500)),  # High variance
            "high_risk_country_transaction": 1 if random.random() < 0.70 else 0,  # Very common
            "unusual_night_transaction": 1 if random.random() < 0.65 else 0,  # Common
            "address_changed": 1 if random.random() < 0.60 else 0,  # Common
            "phone_changed": 1 if random.random() < 0.55 else 0,  # Common
            "email_changed": 1 if random.random() < 0.50 else 0,  # Common
            "country_changed": 1 if random.random() < 0.40 else 0,  # Moderate
            "income_change_percentage": abs(np.random.normal(150, 50)),  # Large changes
            "employment_changed": 1 if random.random() < 0.45 else 0,  # Common
            "recent_credit_requests": max(0, int(np.random.normal(8, 3))),  # 5-11 requests
            "label": 1
        }
    else:  # medium risk fraudster
        return {
            "avg_delay_days": abs(np.random.normal(12, 6)),  # Moderate delay
            "payment_instability": abs(np.random.normal(0.40, 0.12)),  # Moderate instability
            "credit_utilization": abs(np.random.normal(0.65, 0.15)),  # High utilization
            "monthly_transaction_count": int(abs(np.random.normal(28, 10))),  # Elevated activity
            "transaction_amount_std": abs(np.random.normal(800, 300)),  # Moderate variance
            "high_risk_country_transaction": 1 if random.random() < 0.35 else 0,  # Moderate
            "unusual_night_transaction": 1 if random.random() < 0.30 else 0,  # Moderate
            "address_changed": 1 if random.random() < 0.30 else 0,  # Moderate
            "phone_changed": 1 if random.random() < 0.28 else 0,  # Moderate
            "email_changed": 1 if random.random() < 0.25 else 0,  # Moderate
            "country_changed": 1 if random.random() < 0.15 else 0,  # Lower
            "income_change_percentage": abs(np.random.normal(50, 25)),  # Moderate changes
            "employment_changed": 1 if random.random() < 0.20 else 0,  # Moderate
            "recent_credit_requests": max(0, int(np.random.normal(5, 2))),  # 3-7 requests
            "label": 1
        }

def generate_dataset(n_samples: int = 3000, fraud_ratio: float = 0.25) -> List[Dict]:
    """
    Generate synthetic dataset with realistic class imbalance
    
    Args:
        n_samples: Total number of samples to generate
        fraud_ratio: Proportion of fraudulent cases (default 25%)
    
    Returns:
        List of client dictionaries
    """
    n_fraud = int(n_samples * fraud_ratio)
    n_legitimate = n_samples - n_fraud
    
    dataset = []
    
    # Generate legitimate clients
    for i in range(n_legitimate):
        client = generate_legitimate_client()
        client["client_id"] = f"CLIENT_{i:06d}"
        dataset.append(client)
    
    # Generate fraudulent clients
    for i in range(n_fraud):
        client = generate_fraudulent_client()
        client["client_id"] = f"CLIENT_{n_legitimate + i:06d}"
        dataset.append(client)
    
    # Shuffle dataset
    random.shuffle(dataset)
    
    return dataset

if __name__ == "__main__":
    # Generate 3000 samples (75% legitimate, 25% fraudulent)
    print("Generating synthetic fraud detection dataset...")
    dataset = generate_dataset(n_samples=3000, fraud_ratio=0.25)
    
    # Save to JSON
    output_path = "data/synthetic_dataset.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(dataset, f, indent=2)
    
    # Print statistics
    fraud_count = sum(1 for client in dataset if client['label'] == 1)
    legitimate_count = len(dataset) - fraud_count
    
    print(f"✓ Dataset generated successfully!")
    print(f"  Total samples: {len(dataset)}")
    print(f"  Legitimate clients: {legitimate_count} ({legitimate_count/len(dataset)*100:.1f}%)")
    print(f"  Fraudulent clients: {fraud_count} ({fraud_count/len(dataset)*100:.1f}%)")
    print(f"  Saved to: {output_path}")
