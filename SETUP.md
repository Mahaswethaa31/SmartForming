# Setup Guide

## Quick Start

### 1. Prerequisites
- Node.js 18+
- Python 3.9+
- MongoDB 5+ (or use Docker)
- Docker & Docker Compose (optional)

### 2. Environment Setup

#### Backend
```bash
cd backend
cp env.example .env
# Edit .env with your MongoDB URI, JWT secret, and API keys
```

**Required in `.env`:**
- `MONGO_URI` - MongoDB connection string
- `JWT_SECRET` - Secret key for JWT tokens

**Optional (for full functionality):**
- `OPENWEATHER_API_KEY` - For weather forecasts
- `LLM_API_KEY` - For AI chat (Gemini or OpenAI)
- `MARKET_API_KEY` - For market prices

#### Frontend
```bash
cd frontend
# No .env needed for basic setup
# API URL defaults to http://localhost:5000
```

### 3. Install Dependencies

**Backend:**
```bash
cd backend
npm install
```

**Frontend:**
```bash
cd frontend
npm install
```

**ML Services:**
```bash
# Crop Recommendation
cd ml_services/crop_reco
pip install -r requirements.txt

# Fertilizer Recommendation
cd ml_services/fertilizer_reco
pip install -r requirements.txt

# Disease Detection
cd ml_services/disease_detector
pip install -r requirements.txt
```

### 4. Download Datasets

Place datasets in `data/raw/`:

1. **Crop Recommendation**
   - Source: https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
   - Save as: `data/raw/crop_recommendation.csv`

2. **Fertilizer Prediction**
   - Source: https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction
   - Save as: `data/raw/fertilizer_prediction.csv`

3. **PlantVillage (Disease Detection)**
   - Source: https://www.kaggle.com/datasets/emmarex/plantdisease
   - Extract to: `data/raw/plantvillage/`

### 5. Train ML Models

**Crop Recommendation:**
```bash
cd ml_services/crop_reco
python train_crop_reco.py
```

**Fertilizer Recommendation:**
```bash
cd ml_services/fertilizer_reco
python train_fertilizer.py
```

**Disease Detection:**
```bash
cd ml_services/disease_detector
python train_disease.py
```

Models will be saved in respective `models/` directories.

### 6. Start Services

#### Option A: Docker Compose (Recommended)
```bash
docker-compose up --build
```

#### Option B: Manual Start

**Terminal 1 - MongoDB:**
```bash
mongod
# or
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

**Terminal 2 - Backend:**
```bash
cd backend
npm start
```

**Terminal 3 - ML Services:**
```bash
# Crop Recommendation
cd ml_services/crop_reco
python app.py

# Fertilizer (new terminal)
cd ml_services/fertilizer_reco
python app.py

# Disease Detector (new terminal)
cd ml_services/disease_detector
python app.py
```

**Terminal 4 - Frontend:**
```bash
cd frontend
npm start
```

### 7. Access Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- ML Services:
  - Crop: http://localhost:8001
  - Fertilizer: http://localhost:8002
  - Disease: http://localhost:8003

## Testing

1. **Register a new user** at http://localhost:3000/register
2. **Login** and access the dashboard
3. **Test Crop Recommendation:**
   - Go to Crop Recommendation
   - Fill in soil NPK, pH, weather data, land size, and quality
   - Get recommendations

4. **Test Disease Detection:**
   - Upload a leaf image
   - Get disease diagnosis and treatment

5. **Test Chat:**
   - Ask farming questions (requires LLM_API_KEY)

## Troubleshooting

### ML Services Not Responding
- Ensure models are trained and saved in `models/` directories
- Check service logs for errors
- Verify ports 8001, 8002, 8003 are available

### MongoDB Connection Error
- Verify MongoDB is running
- Check `MONGO_URI` in backend `.env`
- For Docker: ensure MongoDB container is running

### Frontend Can't Connect to Backend
- Verify backend is running on port 5000
- Check CORS settings in `backend/server.js`
- Verify `VITE_API_URL` in frontend (defaults to http://localhost:5000)

### Authentication Issues
- Clear browser cookies/localStorage
- Verify JWT_SECRET is set in backend `.env`
- Check token expiration settings

## Production Deployment

1. Build frontend:
```bash
cd frontend
npm run build
```

2. Set `NODE_ENV=production` in backend `.env`

3. Use production MongoDB URI

4. Configure reverse proxy (nginx) for frontend and backend

5. Use environment variables for all API keys

6. Enable HTTPS

7. Set secure cookie flags in production

## Security Notes

- **NEVER commit `.env` files**
- Store all API keys in backend `.env` only
- Use strong JWT_SECRET in production
- Enable HTTPS in production
- Use HttpOnly cookies for JWT tokens
- Validate all user inputs
- Rate limit API endpoints

