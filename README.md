# Smart Indian Farmer Assistant

AI-powered web application for Indian farmers providing crop recommendations, fertilizer advice, disease detection, weather forecasts, and multilingual support.

## Project Structure

```
new_project_satyabama/
├── frontend/              # React frontend application
├── backend/               # Node.js + Express backend
├── ml_services/           # Python ML microservices
│   ├── crop_reco/
│   ├── fertilizer_reco/
│   └── disease_detector/
├── infra/                 # Docker configuration
├── data/                  # Datasets (download here)
│   └── raw/
└── README.md
```

## Prerequisites

- Node.js (v16+)
- Python (v3.8+)
- MongoDB (v5+)
- Docker & Docker Compose (optional, for containerized deployment)

## Quick Start

### 1. Environment Setup

Copy `.env.example` to `.env` in the backend directory and fill in your credentials:

```bash
cd backend
cp .env.example .env
# Edit .env with your MongoDB URI, JWT secret, and API keys
```

### 2. Install Dependencies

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
cd ml_services/crop_reco
pip install -r requirements.txt

cd ../fertilizer_reco
pip install -r requirements.txt

cd ../disease_detector
pip install -r requirements.txt
```

### 3. Train ML Models (First Time)

Run the training notebooks to generate model artifacts:

```bash
# Crop Recommendation
cd ml_services/crop_reco
jupyter notebook train_crop_reco.ipynb

# Fertilizer Recommendation
cd ml_services/fertilizer_reco
jupyter notebook train_fertilizer.ipynb

# Disease Detection
cd ml_services/disease_detector
jupyter notebook train_disease.ipynb
```

Models will be saved in respective `models/` directories.

### 4. Start Services

**Option A: Docker Compose (Recommended)**
```bash
docker-compose up --build
```

**Option B: Manual Start**

Terminal 1 - MongoDB:
```bash
mongod
# or if using Docker:
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

Terminal 2 - Backend:
```bash
cd backend
npm start
```

Terminal 3 - ML Services:
```bash
# Crop Recommendation Service
cd ml_services/crop_reco
python app.py

# Fertilizer Service (new terminal)
cd ml_services/fertilizer_reco
python app.py

# Disease Detector (new terminal)
cd ml_services/disease_detector
python app.py
```

Terminal 4 - Frontend:
```bash
cd frontend
npm start
```

### 5. Access Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- ML Services:
  - Crop Recommendation: http://localhost:8001
  - Fertilizer Recommendation: http://localhost:8002
  - Disease Detection: http://localhost:8003

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `GET /api/profile` - Get user profile (requires auth)

### ML Services
- `POST /ml/crop-recommend` - Get crop recommendations
- `POST /ml/fertilizer-recommend` - Get fertilizer recommendations
- `POST /ml/disease-detect` - Detect plant disease from image

### Weather & Market
- `GET /api/weather?lat=&lon=` - Get weather forecast
- `GET /api/market?district=` - Get market prices

### Chat
- `POST /api/chat` - Chat with AI assistant

## Dataset Downloads

Download datasets to `data/raw/`:

1. **Crop Recommendation Dataset**
   - Source: https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
   - Place CSV in: `data/raw/crop_recommendation.csv`

2. **Fertilizer Prediction Dataset**
   - Source: https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction
   - Place CSV in: `data/raw/fertilizer_prediction.csv`

3. **PlantVillage Disease Dataset**
   - Source: https://www.kaggle.com/datasets/emmarex/plantdisease
   - Extract images to: `data/raw/plantvillage/`

4. **Agmarknet Market Prices**
   - Source: https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi
   - Place CSV in: `data/raw/agmarknet/`

## Security Notes

- **NEVER commit `.env` files** - They contain sensitive API keys
- All API keys should be stored in `backend/.env` only
- Frontend should use environment variables prefixed with `REACT_APP_` for public config only
- JWT tokens are stored in HttpOnly cookies for security

## Development

### Running Tests
```bash
# Backend tests
cd backend
npm test

# Frontend tests
cd frontend
npm test
```

### Code Structure

- **Frontend**: React components with React Router v6, Axios for API calls, i18n for translations
- **Backend**: Express REST API with Mongoose for MongoDB, JWT authentication
- **ML Services**: FastAPI microservices with trained models for inference

## License

MIT

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

