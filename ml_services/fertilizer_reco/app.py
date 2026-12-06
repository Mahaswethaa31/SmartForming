from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import joblib
import numpy as np
import os
import yaml
from typing import Optional, List

app = FastAPI(title="Fertilizer Recommendation Service")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load model
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "fertilizer_model.joblib")
RULES_PATH = os.path.join(os.path.dirname(__file__), "fertilizer_rules.yaml")

model = None
rules = None

# Load model if exists
try:
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print(f"[OK] Loaded model from {MODEL_PATH}")
    else:
        print(f"[WARN] Model not found. Using rule-based recommendations.")
except Exception as e:
    print(f"[WARN] Error loading model: {e}")

# Load rules
try:
    if os.path.exists(RULES_PATH):
        with open(RULES_PATH, 'r') as f:
            rules = yaml.safe_load(f)
        print(f"[OK] Loaded rules from {RULES_PATH}")
    else:
        # Default rules
        rules = {
            "default": {
                "N_deficit": {"fertilizer": "Urea", "dosage_per_acre": 50, "unit": "kg"},
                "P_deficit": {"fertilizer": "DAP", "dosage_per_acre": 30, "unit": "kg"},
                "K_deficit": {"fertilizer": "MOP", "dosage_per_acre": 25, "unit": "kg"}
            }
        }
        print("[WARN] Using default fertilizer rules")
except Exception as e:
    print(f"[WARN] Error loading rules: {e}")

class FertilizerRequest(BaseModel):
    crop: str
    N: float
    P: float
    K: float
    pH: float
    landSize: Optional[float] = 1.0
    cropStage: Optional[str] = "vegetative"

# Optimal NPK ranges (example - adjust based on crop)
OPTIMAL_NPK = {
    "rice": {"N": 120, "P": 60, "K": 60},
    "wheat": {"N": 120, "P": 60, "K": 40},
    "cotton": {"N": 100, "P": 50, "K": 50},
    "maize": {"N": 120, "P": 60, "K": 40},
    "default": {"N": 100, "P": 50, "K": 50}
}

@app.get("/")
def root():
    return {
        "service": "Fertilizer Recommendation",
        "status": "running",
        "model_loaded": model is not None
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/predict")
def predict(request: FertilizerRequest):
    try:
        crop_lower = request.crop.lower()
        optimal = OPTIMAL_NPK.get(crop_lower, OPTIMAL_NPK["default"])
        
        # Calculate deficits
        n_deficit = max(0, optimal["N"] - request.N)
        p_deficit = max(0, optimal["P"] - request.P)
        k_deficit = max(0, optimal["K"] - request.K)
        
        recommendations = []
        
        # N recommendation
        if n_deficit > 20:
            n_dosage = (n_deficit / 46) * request.landSize  # Urea is 46% N
            recommendations.append({
                "name": "Urea",
                "dosage": f"{n_dosage:.1f} kg per {request.landSize} acre(s)",
                "schedule": "Apply in 2-3 splits during vegetative stage",
                "reason": f"Low nitrogen ({request.N} ppm, optimal: {optimal['N']} ppm)"
            })
        
        # P recommendation
        if p_deficit > 10:
            p_dosage = (p_deficit / 46) * request.landSize  # DAP is 46% P2O5
            recommendations.append({
                "name": "DAP (Diammonium Phosphate)",
                "dosage": f"{p_dosage:.1f} kg per {request.landSize} acre(s)",
                "schedule": "Apply at sowing/transplanting",
                "reason": f"Low phosphorus ({request.P} ppm, optimal: {optimal['P']} ppm)"
            })
        
        # K recommendation
        if k_deficit > 10:
            k_dosage = (k_deficit / 60) * request.landSize  # MOP is 60% K2O
            recommendations.append({
                "name": "MOP (Muriate of Potash)",
                "dosage": f"{k_dosage:.1f} kg per {request.landSize} acre(s)",
                "schedule": "Apply before flowering",
                "reason": f"Low potassium ({request.K} ppm, optimal: {optimal['K']} ppm)"
            })
        
        # pH adjustment
        if request.pH < 6.0:
            recommendations.append({
                "name": "Lime",
                "dosage": "500-1000 kg per acre",
                "schedule": "Apply 2-3 months before sowing",
                "reason": f"Soil is acidic (pH: {request.pH}). Apply lime to raise pH to 6.5-7.0"
            })
        elif request.pH > 7.5:
            recommendations.append({
                "name": "Gypsum",
                "dosage": "200-500 kg per acre",
                "schedule": "Apply before sowing",
                "reason": f"Soil is alkaline (pH: {request.pH}). Apply gypsum to lower pH"
            })
        
        if not recommendations:
            recommendations.append({
                "name": "Balanced NPK",
                "dosage": "No immediate fertilizer needed",
                "schedule": "Monitor soil regularly",
                "reason": "Soil NPK levels are within optimal range"
            })
        
        return {
            "fertilizers": recommendations,
            "soil_analysis": {
                "N": request.N,
                "P": request.P,
                "K": request.K,
                "pH": request.pH,
                "optimal_N": optimal["N"],
                "optimal_P": optimal["P"],
                "optimal_K": optimal["K"]
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)

