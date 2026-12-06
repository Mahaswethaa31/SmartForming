from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import tensorflow as tf
from PIL import Image
import io
import os
import base64
import requests
import json

app = FastAPI(title="Disease Detection Service")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load model
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "disease_model.h5")
CLASS_LABELS_PATH = os.path.join(os.path.dirname(__file__), "models", "class_labels.json")
model = None
class_labels_dict = {}
DISEASE_LABELS = []

# Load class labels from JSON if available
try:
    if os.path.exists(CLASS_LABELS_PATH):
        import json
        with open(CLASS_LABELS_PATH, 'r') as f:
            class_labels_dict = json.load(f)
        # Convert to list in order
        max_idx = max([int(k) for k in class_labels_dict.keys()])
        DISEASE_LABELS = [class_labels_dict[str(i)] for i in range(max_idx + 1)]
        print(f"[OK] Loaded {len(DISEASE_LABELS)} class labels from {CLASS_LABELS_PATH}")
    else:
        # Fallback to default labels
        DISEASE_LABELS = [
            "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust", "Apple___healthy",
            "Corn___Cercospora_leaf_spot", "Corn___Common_rust", "Corn___Northern_Leaf_Blight", "Corn___healthy",
            "Grape___Black_rot", "Grape___Esca", "Grape___Leaf_blight", "Grape___healthy",
            "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
            "Tomato___Bacterial_spot", "Tomato___Early_blight", "Tomato___Late_blight",
            "Tomato___Leaf_Mold", "Tomato___Septoria_leaf_spot", "Tomato___Spider_mites",
            "Tomato___Target_Spot", "Tomato___Yellow_Leaf_Curl_Virus", "Tomato___healthy"
        ]
        print(f"[WARN] Using default class labels ({len(DISEASE_LABELS)} classes)")
except Exception as e:
    print(f"[WARN] Error loading class labels: {e}")
    DISEASE_LABELS = []

# Disease explanations and treatment recommendations
# Matching exact folder names from PlantVillage dataset
DISEASE_EXPLANATIONS = {
    "Pepper__bell___Bacterial_spot": {
        "explanation": "Bacterial spot is a common disease affecting bell peppers, caused by Xanthomonas bacteria. It appears as small, water-soaked spots on leaves that turn brown and may have yellow halos.",
        "cure_steps": [
            "Remove and destroy infected leaves and fruits immediately",
            "Apply copper-based bactericide (e.g., Copper Oxychloride)",
            "Avoid overhead irrigation - water at the base of plants",
            "Use disease-free seeds and practice crop rotation",
            "Maintain proper spacing for good air circulation",
            "Apply preventive sprays before symptoms appear"
        ],
        "pesticide": "Copper-based bactericide (Copper Oxychloride or Copper Hydroxide)",
        "fertilizer": "Balanced NPK fertilizer. Avoid excess nitrogen which can make plants more susceptible."
    },
    "Pepper__bell___healthy": {
        "explanation": "The bell pepper plant is healthy with no visible signs of disease. Leaves are green and vibrant.",
        "cure_steps": [
            "Plant is healthy - no treatment needed",
            "Continue regular monitoring for early detection",
            "Maintain good agricultural practices: proper spacing, adequate water, balanced nutrition",
            "Apply preventive fungicides during high-risk periods",
            "Keep field clean of debris"
        ],
        "pesticide": "No pesticide needed. Use preventive measures only.",
        "fertilizer": "Continue with balanced NPK fertilizer (e.g., 19:19:19) at recommended intervals"
    },
    "Potato___Early_blight": {
        "explanation": "Early blight is a fungal disease caused by Alternaria solani. It appears as dark brown spots with concentric rings on older leaves, often starting from the bottom of the plant.",
        "cure_steps": [
            "Remove infected leaves as soon as symptoms appear",
            "Apply fungicide containing chlorothalonil, mancozeb, or azoxystrobin",
            "Mulch around plants to prevent soil splash",
            "Water at base, avoid wetting leaves",
            "Practice crop rotation (don't plant potatoes in same field for 3-4 years)",
            "Remove and destroy crop debris after harvest"
        ],
        "pesticide": "Chlorothalonil (Bravo), Mancozeb, or Azoxystrobin",
        "fertilizer": "Balanced NPK. Avoid excess nitrogen. Apply potassium to strengthen plant resistance."
    },
    "Potato___Late_blight": {
        "explanation": "Late blight is a devastating fungal disease caused by Phytophthora infestans. It causes rapid leaf death with dark, water-soaked lesions and white fungal growth on undersides.",
        "cure_steps": [
            "Remove and destroy infected plants immediately to prevent spread",
            "Apply fungicide containing chlorothalonil, mancozeb, or metalaxyl",
            "Avoid overhead irrigation - use drip irrigation",
            "Plant resistant varieties next season",
            "Destroy all infected tubers - do not store",
            "Practice strict crop rotation"
        ],
        "pesticide": "Chlorothalonil (Bravo), Mancozeb, or Metalaxyl-based fungicides",
        "fertilizer": "Reduce nitrogen application. Increase potassium for better resistance."
    },
    "Potato___healthy": {
        "explanation": "The potato plant is healthy with no visible signs of disease. Leaves are green and plants are growing normally.",
        "cure_steps": [
            "Plant is healthy - no treatment needed",
            "Continue regular monitoring for early detection",
            "Maintain good agricultural practices",
            "Apply preventive fungicides during high humidity periods",
            "Keep field free of weeds and debris"
        ],
        "pesticide": "No pesticide needed. Use preventive measures only.",
        "fertilizer": "Continue with balanced NPK fertilizer (e.g., 12:12:17) for optimal growth"
    },
    "Tomato_Bacterial_spot": {
        "explanation": "Bacterial spot on tomatoes is caused by Xanthomonas species. It appears as small, dark, water-soaked spots on leaves, stems, and fruits that may have yellow halos.",
        "cure_steps": [
            "Remove and destroy infected plant parts immediately",
            "Apply copper-based bactericide (Copper Oxychloride)",
            "Avoid overhead irrigation - water at soil level",
            "Use disease-free seeds and transplants",
            "Practice crop rotation (3-4 years)",
            "Maintain proper spacing for air circulation",
            "Sterilize tools between plants"
        ],
        "pesticide": "Copper-based bactericide (Copper Oxychloride or Copper Hydroxide)",
        "fertilizer": "Balanced NPK. Avoid excess nitrogen. Apply calcium to strengthen cell walls."
    },
    "Tomato_Early_blight": {
        "explanation": "Early blight is a fungal disease caused by Alternaria solani. It shows as dark brown spots with concentric rings on older leaves, starting from the bottom.",
        "cure_steps": [
            "Remove infected leaves promptly",
            "Apply fungicide containing chlorothalonil, mancozeb, or azoxystrobin",
            "Mulch around plants to prevent soil splash",
            "Water at base, avoid wetting leaves",
            "Prune lower leaves to improve air circulation",
            "Practice crop rotation",
            "Remove crop debris after harvest"
        ],
        "pesticide": "Chlorothalonil (Bravo), Mancozeb, or Azoxystrobin",
        "fertilizer": "Balanced NPK. Increase potassium. Avoid excess nitrogen."
    },
    "Tomato_Leaf_Mold": {
        "explanation": "Leaf mold is a fungal disease caused by Passalora fulva. It appears as yellow patches on upper leaf surfaces with velvety olive-green mold on the underside.",
        "cure_steps": [
            "Remove infected leaves immediately",
            "Apply fungicide containing chlorothalonil or mancozeb",
            "Improve air circulation by proper spacing and pruning",
            "Reduce humidity in greenhouse/tunnel environments",
            "Water at base, avoid overhead irrigation",
            "Use resistant varieties if available",
            "Practice crop rotation"
        ],
        "pesticide": "Chlorothalonil (Bravo) or Mancozeb",
        "fertilizer": "Balanced NPK. Ensure adequate calcium and magnesium."
    },
    "Tomato_mosaic_virus": {
        "explanation": "Tomato mosaic virus (ToMV) is a viral disease that causes mottled, distorted leaves with yellow and green patches. Fruits may be discolored and misshapen.",
        "cure_steps": [
            "Remove and destroy infected plants immediately (virus cannot be cured)",
            "Control aphids and other insect vectors",
            "Use virus-free seeds and transplants",
            "Sterilize tools and hands between plants",
            "Avoid smoking near plants (tobacco can carry virus)",
            "Plant resistant varieties",
            "Practice strict sanitation"
        ],
        "pesticide": "No direct treatment. Control insect vectors with insecticides (e.g., Imidacloprid, Acetamiprid)",
        "fertilizer": "Balanced NPK. Healthy plants may show less severe symptoms."
    },
    "Tomato_YellowLeafCurl_Virus": {
        "explanation": "Yellow leaf curl virus (TYLCV) is a viral disease transmitted by whiteflies. It causes yellowing, curling, and stunting of leaves, leading to reduced fruit production.",
        "cure_steps": [
            "Remove and destroy infected plants (virus cannot be cured)",
            "Control whitefly populations with insecticides",
            "Use yellow sticky traps to monitor whiteflies",
            "Plant resistant varieties (TYLCV-resistant)",
            "Use row covers to exclude whiteflies",
            "Remove weeds that host whiteflies",
            "Practice crop rotation"
        ],
        "pesticide": "Control whiteflies with insecticides: Imidacloprid, Thiamethoxam, or Spinosad",
        "fertilizer": "Balanced NPK. Healthy plants may tolerate infection better."
    },
    "Tomato_Spider_mites_Two_spotted_spider_mite": {
        "explanation": "Spider mites are tiny arachnids that feed on plant sap, causing stippling, yellowing, and webbing on leaves. Two-spotted spider mite is the most common species.",
        "cure_steps": [
            "Spray plants with water to dislodge mites",
            "Apply miticide containing abamectin, spiromesifen, or hexythiazox",
            "Release predatory mites (biological control)",
            "Improve humidity - spider mites thrive in dry conditions",
            "Remove heavily infested leaves",
            "Apply neem oil or horticultural oil",
            "Keep field free of weeds that host mites"
        ],
        "pesticide": "Miticide: Abamectin, Spiromesifen, or Hexythiazox. Neem oil for organic control.",
        "fertilizer": "Balanced NPK. Avoid excess nitrogen which can attract mites."
    },
    "Tomato_Late_blight": {
        "explanation": "Late blight is a devastating fungal disease caused by Phytophthora infestans. It causes rapid leaf death with dark, water-soaked lesions and white fungal growth on undersides. This is the same pathogen that caused the Irish Potato Famine.",
        "cure_steps": [
            "Remove and destroy infected plants immediately to prevent spread",
            "Apply fungicide containing chlorothalonil, mancozeb, or metalaxyl",
            "Avoid overhead irrigation - use drip irrigation",
            "Plant resistant varieties next season",
            "Destroy all infected fruits - do not consume",
            "Practice strict crop rotation (3-4 years)",
            "Improve air circulation through proper spacing"
        ],
        "pesticide": "Chlorothalonil (Bravo), Mancozeb, or Metalaxyl-based fungicides. Apply preventively.",
        "fertilizer": "Balanced NPK. Reduce nitrogen. Increase potassium for better resistance."
    },
    "Tomato_Septoria_leaf_spot": {
        "explanation": "Septoria leaf spot is a fungal disease caused by Septoria lycopersici. It appears as small, circular spots with dark borders and gray centers on leaves. Spots may have black specks (pycnidia) in the center.",
        "cure_steps": [
            "Remove infected leaves immediately, especially lower leaves",
            "Apply fungicide containing chlorothalonil, mancozeb, or copper-based fungicides",
            "Mulch around plants to prevent soil splash",
            "Water at base, avoid wetting leaves",
            "Prune lower leaves to improve air circulation",
            "Practice crop rotation (3-4 years)",
            "Remove and destroy crop debris after harvest"
        ],
        "pesticide": "Chlorothalonil (Bravo), Mancozeb, or Copper-based fungicides",
        "fertilizer": "Balanced NPK. Ensure adequate potassium. Avoid excess nitrogen."
    },
    "Tomato__Target_Spot": {
        "explanation": "Target spot (also called Corynespora leaf spot) is a fungal disease caused by Corynespora cassiicola. It appears as circular, target-like lesions with concentric rings on leaves, stems, and fruits.",
        "cure_steps": [
            "Remove infected leaves and fruits immediately",
            "Apply fungicide containing azoxystrobin, pyraclostrobin, or chlorothalonil",
            "Improve air circulation through proper spacing and pruning",
            "Water at base, avoid overhead irrigation",
            "Use resistant varieties if available",
            "Practice crop rotation",
            "Remove crop debris after harvest"
        ],
        "pesticide": "Azoxystrobin, Pyraclostrobin, or Chlorothalonil-based fungicides",
        "fertilizer": "Balanced NPK. Ensure adequate calcium and magnesium."
    },
    "Tomato__Tomato_mosaic_virus": {
        "explanation": "Tomato mosaic virus (ToMV) is a viral disease that causes mottled, distorted leaves with yellow and green patches. Fruits may be discolored and misshapen. The virus is highly contagious and spreads through contact.",
        "cure_steps": [
            "Remove and destroy infected plants immediately (virus cannot be cured)",
            "Control aphids and other insect vectors",
            "Use virus-free seeds and transplants",
            "Sterilize tools and hands between plants",
            "Avoid smoking near plants (tobacco can carry virus)",
            "Plant resistant varieties (Tm-2, Tm-22)",
            "Practice strict sanitation and hygiene"
        ],
        "pesticide": "No direct treatment. Control insect vectors with insecticides (e.g., Imidacloprid, Acetamiprid)",
        "fertilizer": "Balanced NPK. Healthy plants may show less severe symptoms."
    },
    "Tomato__Tomato_YellowLeaf__Curl_Virus": {
        "explanation": "Yellow leaf curl virus (TYLCV) is a viral disease transmitted by whiteflies. It causes yellowing, curling, and stunting of leaves, leading to reduced fruit production. The leaves curl upward and inward, giving a characteristic appearance.",
        "cure_steps": [
            "Remove and destroy infected plants (virus cannot be cured)",
            "Control whitefly populations with insecticides",
            "Use yellow sticky traps to monitor whiteflies",
            "Plant resistant varieties (TYLCV-resistant hybrids)",
            "Use row covers to exclude whiteflies",
            "Remove weeds that host whiteflies (especially nightshade family)",
            "Practice crop rotation and field sanitation"
        ],
        "pesticide": "Control whiteflies with insecticides: Imidacloprid, Thiamethoxam, or Spinosad",
        "fertilizer": "Balanced NPK. Healthy plants may tolerate infection better."
    },
    "Tomato_healthy": {
        "explanation": "The tomato plant is healthy with no visible signs of disease or pest damage. Leaves are green and plants are growing normally.",
        "cure_steps": [
            "Plant is healthy - no treatment needed",
            "Continue regular monitoring for early detection",
            "Maintain good agricultural practices: proper spacing, adequate water, balanced nutrition",
            "Apply preventive fungicides during high-risk periods",
            "Keep field clean of debris and weeds"
        ],
        "pesticide": "No pesticide needed. Use preventive measures only.",
        "fertilizer": "Continue with balanced NPK fertilizer (e.g., 19:19:19) with additional calcium for fruit quality"
    },
    "default": {
        "explanation": "Disease detected but specific information not available. Consult local agricultural extension office for accurate diagnosis and treatment.",
        "cure_steps": [
            "Remove infected plant parts",
            "Apply appropriate fungicide/bactericide based on disease type",
            "Improve air circulation through proper spacing",
            "Practice crop rotation",
            "Monitor regularly for early detection",
            "Consult local agricultural extension office for specific treatment"
        ],
        "pesticide": "Consult local agricultural extension office for specific pesticide recommendation",
        "fertilizer": "Balanced NPK fertilizer. Consult extension office for specific recommendations."
    }
}

def get_label_for_index(idx: int) -> str:
    """Return the canonical class label for a prediction index."""
    if str(idx) in class_labels_dict:
        return class_labels_dict[str(idx)]
    if 0 <= idx < len(DISEASE_LABELS):
        return DISEASE_LABELS[idx]
    return None

try:
    if os.path.exists(MODEL_PATH):
        model = tf.keras.models.load_model(MODEL_PATH)
        print(f"[OK] Loaded model from {MODEL_PATH}")
        if len(DISEASE_LABELS) > 0:
            print(f"[OK] Model supports {len(DISEASE_LABELS)} disease classes")
        else:
            print(f"[WARN] No class labels loaded")
    else:
        print(f"[WARN] Model not found at {MODEL_PATH}. Please train the model first.")
except Exception as e:
    print(f"[WARN] Error loading model: {e}")

def validate_image_with_gemini(image_bytes: bytes) -> bool:
    """Validate if uploaded image is actually a plant/leaf image using Gemini API"""
    try:
        gemini_api_key = os.getenv('LLM_API_KEY')
        gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro-vision:generateContent?key={gemini_api_key}"
        
        # Convert image to base64
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        # Prepare request - using correct Gemini Vision API format
        payload = {
            "contents": [{
                "parts": [
                    {
                        "text": "Look at this image. Is this a plant leaf or plant part? Respond with ONLY 'yes' if it's a plant leaf/part, or 'no' if it's not (like a person, animal, object, etc.). Just 'yes' or 'no', nothing else."
                    },
                    {
                        "inlineData": {
                            "mimeType": "image/jpeg",
                            "data": image_base64
                        }
                    }
                ]
            }]
        }
        
        response = requests.post(gemini_url, json=payload, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            text = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '').lower().strip()
            print(f"[INFO] Gemini validation response: {text}")
            
            # Check if response indicates it's NOT a plant/leaf (person, animal, object, etc.)
            invalid_keywords = ['no', 'not', 'person', 'human', 'people', 'animal', 'dog', 'cat', 'building', 'object', 'car', 'vehicle']
            if any(keyword in text for keyword in invalid_keywords):
                return False
            
            # Check if response indicates it IS a plant/leaf
            valid_keywords = ['yes', 'plant', 'leaf', 'vegetation', 'crop', 'tree', 'flower', 'stem']
            is_valid = any(keyword in text for keyword in valid_keywords)
            return is_valid
        else:
            # If API fails, allow processing (fallback) but log warning
            print(f"[WARN] Gemini validation failed: {response.status_code} - {response.text[:200]}")
            return True
    except Exception as e:
        print(f"[WARN] Error validating image with Gemini: {e}")
        # If validation fails, allow processing (fallback)
        return True

def preprocess_image(image: Image.Image) -> np.ndarray:
    """Preprocess image for model input"""
    # Resize to 224x224 (adjust based on your model)
    image = image.resize((224, 224))
    # Convert to RGB if needed
    if image.mode != 'RGB':
        image = image.convert('RGB')
    # Convert to array and normalize
    img_array = np.array(image) / 255.0
    # Add batch dimension
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

@app.get("/")
def root():
    return {
        "service": "Disease Detection",
        "status": "running",
        "model_loaded": model is not None
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Please train the model first using train_disease_model.py"
        )
    
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Check file type
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Read image
        contents = await file.read()
        if len(contents) == 0:
            raise HTTPException(status_code=400, detail="Empty file provided")
        
        # Validate if image is actually a plant/leaf using Gemini BEFORE processing
        print("[INFO] Validating image with Gemini Vision API...")
        is_valid_plant_image = validate_image_with_gemini(contents)
        
        if not is_valid_plant_image:
            print("[WARN] Image validation failed - not a plant/leaf image")
            raise HTTPException(
                status_code=400,
                detail="⚠️ WARNING: The uploaded image does not appear to be a plant leaf or plant part. Please upload a clear image of a plant leaf for accurate disease detection. The image you uploaded may be a person, animal, or other object."
            )
        
        print("[OK] Image validation passed - appears to be a plant/leaf")
        
        try:
            image = Image.open(io.BytesIO(contents))
            # Verify it's a valid image
            image.verify()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")
        
        # Reopen image (verify() closes it)
        image = Image.open(io.BytesIO(contents))
        
        # PRIMARY METHOD: Use trained TensorFlow model for disease detection
        print("[INFO] Using trained TensorFlow model for disease detection...")
        
        if model is None:
            raise HTTPException(
                status_code=503,
                detail="Model not loaded. Please train the model first using train_disease_model.py"
            )
        
        # Preprocess
        img_array = preprocess_image(image)
        
        # Predict with error handling
        try:
            predictions = model.predict(img_array, verbose=0)
            predicted_class_idx = np.argmax(predictions[0])
            confidence = float(predictions[0][predicted_class_idx])
            
            # Get top 3 predictions
            top_3_indices = np.argsort(predictions[0])[-3:][::-1]
            top_3_predictions = []
            for idx in top_3_indices:
                label_name = get_label_for_index(idx) or f"Disease_{idx}"
                top_3_predictions.append({
                    "label": label_name,
                    "confidence": float(predictions[0][idx])
                })
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Model prediction error: {str(e)}")
        
        # Get disease label - handle both old and new class formats
        disease_label = get_label_for_index(predicted_class_idx)
        
        # If still not found, use default
        if not disease_label:
            disease_label = f"Disease_{predicted_class_idx}"
            print(f"[WARN] Warning: Unknown class index {predicted_class_idx}, using default label")
        
        # Normalize disease label to match DISEASE_EXPLANATIONS keys
        # Handle variations in folder naming (single vs double vs triple underscores)
        normalized_label = disease_label.replace("___", "__").replace("__", "_")
        
        # Try exact match first
        treatment = DISEASE_EXPLANATIONS.get(disease_label, None)
        
        # If not found, try normalized version
        if not treatment:
            treatment = DISEASE_EXPLANATIONS.get(normalized_label, None)
        
        # If still not found, try case-insensitive match
        if not treatment:
            for key in DISEASE_EXPLANATIONS.keys():
                if key.lower().replace("_", "") == disease_label.lower().replace("_", ""):
                    treatment = DISEASE_EXPLANATIONS[key]
                    disease_label = key  # Update to matched key
                    break
        
        # Fallback to default if still not found
        if not treatment:
            print(f"[WARN] No treatment found for: {disease_label}, using default")
            treatment = DISEASE_EXPLANATIONS["default"]
        
        # Format disease name for display
        display_name = disease_label.replace("___", " - ").replace("__", " - ").replace("_", " ")
        
        return {
            "label": display_name,
            "disease": disease_label,
            "confidence": confidence,
            "top3": top_3_predictions,
            "explanation": treatment.get("explanation", "Disease detected in plant leaf."),
            "cureSteps": treatment["cure_steps"],
            "recommendedPesticide": treatment.get("pesticide", "Consult local agricultural extension office"),
            "recommendedFertilizer": treatment.get("fertilizer", "Balanced NPK fertilizer"),
            "detection_method": "TensorFlow Model"
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"[ERROR] Error in predict: {error_details}")
        print(f"[ERROR] Error type: {type(e).__name__}")
        print(f"[ERROR] Error message: {str(e)}")
        # Return more detailed error in development
        error_msg = f"Prediction error: {str(e)}"
        if "model" in str(e).lower() or "predict" in str(e).lower():
            error_msg += ". Model may need to be retrained."
        raise HTTPException(status_code=500, detail=error_msg)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

