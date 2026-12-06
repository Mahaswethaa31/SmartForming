"""
Crop Recommendation Model Training Script

This script trains a crop recommendation model using soil chemistry, weather data, and land characteristics.

Dataset: Download from https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
Place CSV at: ../../data/raw/crop_recommendation.csv
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import xgboost as xgb
import joblib
import os
import shap

# Set random seed
np.random.seed(42)

def main():
    # Load dataset
    data_path = '../../data/raw/crop_recommendation.csv'
    
    if not os.path.exists(data_path):
        print(f"⚠️  Dataset not found at {data_path}")
        print("Please download from: https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset")
        return
    
    df = pd.read_csv(data_path)
    print(f"✅ Loaded dataset: {df.shape}")
    print(df.head())
    
    # Feature engineering
    if 'landSize' not in df.columns:
        np.random.seed(42)
        df['landSize'] = np.random.uniform(0.5, 10, len(df))
    
    if 'landQuality' not in df.columns:
        def assign_quality(row):
            npk_score = (row['N'] + row['P'] + row['K']) / 3
            ph_score = 1 if 6.0 <= row['pH'] <= 7.0 else 0.5
            total_score = npk_score * ph_score
            if total_score > 80:
                return 2  # High
            elif total_score > 50:
                return 1  # Medium
            else:
                return 0  # Low
        df['landQuality'] = df.apply(assign_quality, axis=1)
    
    if 'soilType' not in df.columns:
        df['soilType'] = df['pH'].apply(lambda x: 1 if 6.0 <= x <= 7.5 else 0)
    
    if 'month' not in df.columns:
        df['month'] = np.random.randint(1, 13, len(df))
    
    print(f"✅ Feature engineering complete. Columns: {df.columns.tolist()}")
    
    # Prepare features
    feature_cols = ['N', 'P', 'K', 'temperature', 'humidity', 'pH', 'rainfall', 'landQuality', 'soilType', 'landSize', 'month']
    X = df[feature_cols].values
    y = df['label'].values if 'label' in df.columns else df.iloc[:, -1].values
    
    print(f"Features shape: {X.shape}")
    print(f"Target shape: {y.shape}")
    print(f"Unique crops: {len(np.unique(y))}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    print(f"Train: {X_train.shape}, Test: {X_test.shape}")
    
    # Train Random Forest
    print("Training Random Forest...")
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf_model.fit(X_train, y_train)
    rf_pred = rf_model.predict(X_test)
    rf_accuracy = accuracy_score(y_test, rf_pred)
    print(f"Random Forest Accuracy: {rf_accuracy:.4f}")
    
    # Train XGBoost
    print("Training XGBoost...")
    xgb_model = xgb.XGBClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    xgb_model.fit(X_train, y_train)
    xgb_pred = xgb_model.predict(X_test)
    xgb_accuracy = accuracy_score(y_test, xgb_pred)
    print(f"XGBoost Accuracy: {xgb_accuracy:.4f}")
    
    # Select best model
    best_model = xgb_model if xgb_accuracy >= rf_accuracy else rf_model
    print(f"Selected model: {'XGBoost' if xgb_accuracy >= rf_accuracy else 'Random Forest'}")
    
    # Train SHAP explainer
    print("Training SHAP explainer...")
    sample_size = min(100, len(X_train))
    X_sample = X_train[:sample_size]
    explainer = shap.TreeExplainer(best_model)
    shap_values = explainer.shap_values(X_sample)
    print("✅ SHAP explainer trained")
    
    # Save model and explainer
    models_dir = 'models'
    os.makedirs(models_dir, exist_ok=True)
    
    model_path = os.path.join(models_dir, 'crop_model.joblib')
    explainer_path = os.path.join(models_dir, 'crop_explainer.joblib')
    
    joblib.dump(best_model, model_path)
    joblib.dump(explainer, explainer_path)
    
    print(f"✅ Model saved to {model_path}")
    print(f"✅ Explainer saved to {explainer_path}")

if __name__ == "__main__":
    main()

