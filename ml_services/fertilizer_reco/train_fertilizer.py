"""
Fertilizer Recommendation Model Training Script

This script creates a rule-based + ML hybrid system for fertilizer recommendations.

Dataset: Download from https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction
Place CSV at: ../../data/raw/fertilizer_prediction.csv
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import joblib
import os
import yaml

np.random.seed(42)

def main():
    # Load dataset
    data_path = '../../data/raw/fertilizer_prediction.csv'
    
    if not os.path.exists(data_path):
        print(f"⚠️  Dataset not found at {data_path}")
        print("Using rule-based system only.")
        df = None
    else:
        df = pd.read_csv(data_path)
        print(f"✅ Loaded dataset: {df.shape}")
        print(df.head())
    
    # If dataset available, train ML model
    if df is not None and 'Fertilizer Name' in df.columns:
        le_crop = LabelEncoder()
        le_soil = LabelEncoder()
        le_fertilizer = LabelEncoder()
        
        df['crop_encoded'] = le_crop.fit_transform(df['Crop Type'])
        df['soil_encoded'] = le_soil.fit_transform(df['Soil Type'])
        df['fertilizer_encoded'] = le_fertilizer.fit_transform(df['Fertilizer Name'])
        
        # Prepare features (adjust column names based on your dataset)
        feature_cols = ['Temperature', 'Humidity', 'Moisture', 'Nitrogen', 'Phosphorous', 'Potassium']
        X = df[['Temperature', 'Humidity', 'Moisture', 'soil_encoded', 'crop_encoded', 'Nitrogen', 'Phosphorous', 'Potassium']].values
        y = df['fertilizer_encoded'].values
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        model = xgb.XGBClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        accuracy = (y_pred == y_test).mean()
        print(f"Fertilizer prediction accuracy: {accuracy:.4f}")
        
        # Save model
        models_dir = 'models'
        os.makedirs(models_dir, exist_ok=True)
        
        joblib.dump(model, os.path.join(models_dir, 'fertilizer_model.joblib'))
        joblib.dump(le_crop, os.path.join(models_dir, 'crop_encoder.joblib'))
        joblib.dump(le_soil, os.path.join(models_dir, 'soil_encoder.joblib'))
        joblib.dump(le_fertilizer, os.path.join(models_dir, 'fertilizer_encoder.joblib'))
        
        print("✅ ML model saved")
    else:
        print("⚠️  Using rule-based system only (no dataset)")
    
    # Create/update fertilizer rules YAML
    rules = {
        'fertilizers': [
            {'name': 'Urea', 'n_content': 46, 'application': 'Top dressing'},
            {'name': 'DAP', 'n_content': 18, 'p_content': 46, 'application': 'Basal'},
            {'name': 'MOP', 'k_content': 60, 'application': 'Basal or top dressing'}
        ],
        'crops': {
            'rice': {'optimal_npk': {'N': 120, 'P': 60, 'K': 60}},
            'wheat': {'optimal_npk': {'N': 120, 'P': 60, 'K': 40}},
            'cotton': {'optimal_npk': {'N': 100, 'P': 50, 'K': 50}}
        }
    }
    
    with open('fertilizer_rules.yaml', 'w') as f:
        yaml.dump(rules, f, default_flow_style=False)
    
    print("✅ Fertilizer rules saved")

if __name__ == "__main__":
    main()

