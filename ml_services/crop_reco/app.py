from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import joblib
import numpy as np
import os
from typing import Optional, List

app = FastAPI(title="Crop Recommendation Service")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load model (will be created by training notebook)
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "crop_model.joblib")
EXPLAINER_PATH = os.path.join(os.path.dirname(__file__), "models", "crop_explainer.joblib")
LABEL_ENCODER_PATH = os.path.join(os.path.dirname(__file__), "models", "label_encoder.joblib")

model = None
explainer = None
label_encoder = None

# Load model if it exists
try:
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print(f"[OK] Loaded model from {MODEL_PATH}")
    else:
        print(f"[WARN] Model not found at {MODEL_PATH}. Please train the model first.")
except Exception as e:
    print(f"[WARN] Error loading model: {e}")

# Load label encoder if it exists
try:
    if os.path.exists(LABEL_ENCODER_PATH):
        label_encoder = joblib.load(LABEL_ENCODER_PATH)
        print(f"[OK] Loaded label encoder from {LABEL_ENCODER_PATH}")
except Exception as e:
    print(f"[WARN] Label encoder not available: {e}")

try:
    if os.path.exists(EXPLAINER_PATH):
        explainer = joblib.load(EXPLAINER_PATH)
        print(f"[OK] Loaded explainer from {EXPLAINER_PATH}")
except Exception as e:
    print(f"[WARN] SHAP explainer not available: {e}")

# Crop labels (update based on your dataset)
CROP_LABELS = [
    "rice", "maize", "chickpea", "kidneybeans", "pigeonpeas",
    "mothbeans", "mungbean", "blackgram", "lentil", "pomegranate",
    "banana", "mango", "grapes", "watermelon", "muskmelon",
    "apple", "orange", "papaya", "coconut", "cotton", "jute", "coffee"
]

# Soil type encoding
SOIL_TYPE_MAP = {
    "Sandy": 0,
    "Loamy": 1,
    "Clay": 2,
    "Sandy Loam": 3,
    "Clay Loam": 4,
    "Silt Loam": 5
}

# Land quality encoding
LAND_QUALITY_MAP = {
    "Low": 0,
    "Medium": 1,
    "High": 2
}

class CropRecommendationRequest(BaseModel):
    N: float
    P: float
    K: float
    pH: float
    temperature: float
    humidity: float
    rainfall: float
    landSize: float
    landQuality: str
    soilType: str
    month: Optional[int] = None

@app.get("/")
def root():
    return {
        "service": "Crop Recommendation",
        "status": "running",
        "model_loaded": model is not None
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/predict")
def predict(request: CropRecommendationRequest):
    if model is None:
        # Return a fallback recommendation based on simple rules
        # This allows the app to work even without a trained model
        crop_suggestion = "rice"  # Default suggestion
        
        # Simple rule-based fallback
        if request.temperature > 25 and request.rainfall > 100:
            crop_suggestion = "rice"
        elif request.temperature > 20 and request.rainfall < 50:
            crop_suggestion = "wheat"
        elif request.pH > 7:
            crop_suggestion = "cotton"
        else:
            crop_suggestion = "maize"
        
        return {
            "top_crop": crop_suggestion,
            "top_candidates": [crop_suggestion, "wheat", "maize"],
            "explanation": f"Recommended {crop_suggestion} based on basic rules (model not trained yet). Please train the model for accurate predictions.",
            "allocation_advice": f"For {request.landSize} acres, consider {crop_suggestion}.",
            "confidence": 0.5,
            "note": "[WARN] Model not trained. This is a basic rule-based recommendation. Train the model for better accuracy."
        }
    
    try:
        # Encode categorical features
        soil_type_encoded = SOIL_TYPE_MAP.get(request.soilType, 1)
        land_quality_encoded = LAND_QUALITY_MAP.get(request.landQuality, 1)
        month = request.month if request.month else 6  # Default to June
        
        # Prepare feature vector
        # Adjust feature order based on your training data
        features = np.array([[
            request.N,
            request.P,
            request.K,
            request.temperature,
            request.humidity,
            request.pH,
            request.rainfall,
            land_quality_encoded,
            soil_type_encoded,
            request.landSize,
            month
        ]])
        
        # Predict
        prediction_encoded = model.predict(features)[0]
        probabilities = None
        
        # Decode prediction using label encoder if available
        if label_encoder is not None:
            top_crop = label_encoder.inverse_transform([prediction_encoded])[0]
            # Get probabilities if available
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(features)[0]
                top_indices = np.argsort(probabilities)[-3:][::-1]
                top_candidates = [label_encoder.inverse_transform([idx])[0] for idx in top_indices]
            else:
                top_candidates = [top_crop]
        else:
            # Fallback to CROP_LABELS if no encoder
            top_crop = CROP_LABELS[prediction_encoded] if prediction_encoded < len(CROP_LABELS) else f"Crop_{prediction_encoded}"
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(features)[0]
                top_indices = np.argsort(probabilities)[-3:][::-1]
                top_candidates = [CROP_LABELS[idx] if idx < len(CROP_LABELS) else f"Crop_{idx}" for idx in top_indices]
            else:
                top_candidates = [top_crop]
        
        # Generate explanation using SHAP if available
        explanation = None
        if explainer is not None:
            try:
                shap_values = explainer.shap_values(features)
                # Simple explanation based on feature importance
                feature_names = ["N", "P", "K", "Temperature", "Humidity", "pH", "Rainfall", "Land Quality", "Soil Type", "Land Size", "Month"]
                top_features = np.argsort(np.abs(shap_values[0]))[-3:][::-1]
                explanation = f"Recommended {top_crop} based on: " + ", ".join([f"{feature_names[i]}" for i in top_features])
            except:
                explanation = f"Recommended {top_crop} based on soil conditions and weather."
        else:
            explanation = f"Recommended {top_crop} based on your soil NPK values ({request.N}, {request.P}, {request.K}), pH ({request.pH}), and weather conditions (temp: {request.temperature}°C, rainfall: {request.rainfall}mm)."
        
        # Land allocation suggestion for large land
        allocation_advice = None
        if request.landSize > 1.0:
            allocation_advice = f"For {request.landSize} acres, consider allocating 60% to {top_crop} and 40% to {top_candidates[1] if len(top_candidates) > 1 else 'other crops'}."
        
        return {
            "top_crop": top_crop,
            "top_candidates": top_candidates[:3],
            "explanation": explanation,
            "allocation_advice": allocation_advice,
            "confidence": float(probabilities[prediction_encoded]) if probabilities is not None else None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

