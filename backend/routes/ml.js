const express = require('express');
const axios = require('axios');
const multer = require('multer');
const { protect } = require('../middleware/auth');
const path = require('path');
const fs = require('fs');

const router = express.Router();

// Configure multer for file uploads
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    const uploadDir = process.env.UPLOAD_DIR || './uploads';
    if (!fs.existsSync(uploadDir)) {
      fs.mkdirSync(uploadDir, { recursive: true });
    }
    cb(null, uploadDir);
  },
  filename: (req, file, cb) => {
    cb(null, `disease_${Date.now()}${path.extname(file.originalname)}`);
  }
});

const upload = multer({
  storage: storage,
  limits: { fileSize: 5 * 1024 * 1024 }, // 5MB
  fileFilter: (req, file, cb) => {
    const allowedTypes = /jpeg|jpg|png|gif/;
    const extname = allowedTypes.test(path.extname(file.originalname).toLowerCase());
    const mimetype = allowedTypes.test(file.mimetype);
    if (mimetype && extname) {
      return cb(null, true);
    }
    cb(new Error('Only image files are allowed'));
  }
});

// @route   POST /ml/crop-recommend
// @desc    Get crop recommendations
// @access  Private
router.post('/crop-recommend', protect, async (req, res) => {
  try {
    const {
      N, P, K,
      pH,
      temperature,
      humidity,
      rainfall,
      landSize,
      landQuality,
      soilType,
      month
    } = req.body;

    // Validate required fields
    if (N === undefined || P === undefined || K === undefined || pH === undefined ||
        temperature === undefined || humidity === undefined || rainfall === undefined ||
        !landSize || !landQuality || !soilType) {
      return res.status(400).json({
        message: 'Missing required fields: N, P, K, pH, temperature, humidity, rainfall, landSize, landQuality, soilType'
      });
    }

    const cropServiceUrl = process.env.CROP_RECO_SERVICE_URL || 'http://localhost:8001';
    
    const response = await axios.post(`${cropServiceUrl}/predict`, {
      N, P, K,
      pH,
      temperature,
      humidity,
      rainfall,
      landSize,
      landQuality,
      soilType,
      month: month || new Date().getMonth() + 1
    }, {
      timeout: 30000
    });

    res.json(response.data);
  } catch (error) {
    console.error('Crop recommendation error:', error.message);
    if (error.code === 'ECONNREFUSED') {
      return res.status(503).json({
        message: 'Crop recommendation service is unavailable. Please ensure the ML service is running.',
        error: 'Service unavailable'
      });
    }
    res.status(500).json({
      message: 'Error getting crop recommendations',
      error: error.message
    });
  }
});

// @route   POST /ml/fertilizer-recommend
// @desc    Get fertilizer recommendations
// @access  Private
router.post('/fertilizer-recommend', protect, async (req, res) => {
  try {
    const { crop, N, P, K, pH, landSize, cropStage } = req.body;

    if (!crop || N === undefined || P === undefined || K === undefined || pH === undefined) {
      return res.status(400).json({
        message: 'Missing required fields: crop, N, P, K, pH'
      });
    }

    const fertilizerServiceUrl = process.env.FERTILIZER_RECO_SERVICE_URL || 'http://localhost:8002';
    
    const response = await axios.post(`${fertilizerServiceUrl}/predict`, {
      crop,
      N, P, K,
      pH,
      landSize: landSize || req.user.landSize || 1,
      cropStage: cropStage || 'vegetative'
    }, {
      timeout: 30000
    });

    res.json(response.data);
  } catch (error) {
    console.error('Fertilizer recommendation error:', error.message);
    if (error.code === 'ECONNREFUSED') {
      return res.status(503).json({
        message: 'Fertilizer recommendation service is unavailable',
        error: 'Service unavailable'
      });
    }
    res.status(500).json({
      message: 'Error getting fertilizer recommendations',
      error: error.message
    });
  }
});

// @route   POST /ml/disease-detect
// @desc    Detect plant disease from image
// @access  Private
router.post('/disease-detect', protect, upload.single('image'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ message: 'No image file provided' });
    }

    const diseaseServiceUrl = process.env.DISEASE_DETECTOR_SERVICE_URL || 'http://localhost:8003';
    
    // Create form data to forward to ML service
    const FormData = require('form-data');
    const formData = new FormData();
    // FastAPI expects 'file' as the parameter name
    formData.append('file', fs.createReadStream(req.file.path), {
      filename: req.file.originalname,
      contentType: req.file.mimetype
    });

    const response = await axios.post(`${diseaseServiceUrl}/predict`, formData, {
      headers: formData.getHeaders(),
      timeout: 60000, // Increased timeout for model prediction
      maxContentLength: Infinity,
      maxBodyLength: Infinity
    });

    // Clean up uploaded file
    fs.unlinkSync(req.file.path);

    res.json(response.data);
  } catch (error) {
    console.error('Disease detection error:', error.message);
    console.error('Error stack:', error.stack);
    if (error.response) {
      console.error('ML Service response:', error.response.data);
    }
    
    // Clean up file on error
    if (req.file && fs.existsSync(req.file.path)) {
      try {
        fs.unlinkSync(req.file.path);
      } catch (unlinkError) {
        console.error('Error cleaning up file:', unlinkError.message);
      }
    }

    if (error.code === 'ECONNREFUSED' || error.code === 'ETIMEDOUT') {
      return res.status(503).json({
        message: 'Disease detection service is unavailable. Please ensure the ML service is running on port 8003.',
        error: 'Service unavailable',
        detail: error.message
      });
    }
    if (error.response) {
      const errorDetail = error.response.data?.detail || error.response.data?.message || error.message;
      console.error('ML Service error detail:', errorDetail);
      return res.status(error.response.status).json({
        message: 'Error detecting disease',
        error: errorDetail,
        statusCode: error.response.status
      });
    }
    res.status(500).json({
      message: 'Error detecting disease',
      error: error.message,
      stack: process.env.NODE_ENV === 'development' ? error.stack : undefined
    });
  }
});

module.exports = router;

