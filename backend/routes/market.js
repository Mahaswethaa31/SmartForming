const express = require('express');
const axios = require('axios');
const { protect } = require('../middleware/auth');

const router = express.Router();

// Estimated prices for common commodities (fallback)
const ESTIMATED_PRICES = {
  rice: 2200,
  wheat: 2100,
  maize: 1800,
  cotton: 6500,
  sugarcane: 3200,
  tomato: 2500,
  potato: 1500,
  onion: 2000,
  chilli: 12000,
  brinjal: 1800
};

// Helper function to get estimated price
function getEstimatedPrice(commodity) {
  const commodityLower = commodity.toLowerCase();
  return ESTIMATED_PRICES[commodityLower] || 2000;
}

// Helper function to get market price from Gemini API
async function getMarketPriceFromGemini(commodity, district, state = 'Tamil Nadu') {
  try {
    const geminiApiKey = process.env.LLM_API_KEY;
    const geminiUrl = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key=${geminiApiKey}`;

    const prompt = `What is the current market price per quintal (in Indian Rupees) for ${commodity} in ${district} district, ${state}, India? 

Respond with ONLY a valid JSON object in this exact format (no markdown, no explanations, just the JSON):
{
  "commodity": "${commodity}",
  "district": "${district}",
  "state": "${state}",
  "price": 2100,
  "minPrice": 2000,
  "maxPrice": 2200,
  "unit": "Quintal",
  "date": "${new Date().toISOString().split('T')[0]}"
}

Provide realistic current market prices. If exact price is unknown, use national average for ${commodity}. Return ONLY the JSON, no other text.`;

    console.log(`Calling Gemini API for ${commodity} in ${district}`);
    const response = await axios.post(geminiUrl, {
      contents: [{
        parts: [{ text: prompt }]
      }]
    }, {
      timeout: 20000,
      headers: {
        'Content-Type': 'application/json'
      }
    });

    console.log('Gemini API response status:', response.status);
    const text = response.data?.candidates?.[0]?.content?.parts?.[0]?.text?.trim() || '';
    console.log('Gemini response text (first 300 chars):', text.substring(0, 300));
    
    // Try to extract JSON from response
    let priceData = null;
    try {
      // Clean the text - remove markdown code blocks, extra whitespace
      let cleanText = text.trim();
      cleanText = cleanText.replace(/```json\s*/g, '').replace(/```\s*/g, '').trim();
      
      // Find JSON object (match first complete JSON object)
      const jsonMatch = cleanText.match(/\{[\s\S]*?\}/);
      if (jsonMatch) {
        priceData = JSON.parse(jsonMatch[0]);
        console.log('Parsed JSON successfully:', priceData);
      } else {
        // Try to parse entire response
        priceData = JSON.parse(cleanText);
      }
      
      // Validate required fields
      if (!priceData.price || !priceData.commodity) {
        console.log('Invalid response format - missing price or commodity');
        throw new Error('Invalid response format');
      }
      
      // Ensure price is a number
      priceData.price = parseFloat(priceData.price) || getEstimatedPrice(commodity);
      priceData.minPrice = parseFloat(priceData.minPrice) || (priceData.price - 100);
      priceData.maxPrice = parseFloat(priceData.maxPrice) || (priceData.price + 100);
      
    } catch (parseError) {
      console.log('JSON parse failed, trying to extract price from text:', text.substring(0, 200));
      
      // If JSON parsing fails, try to extract price number
      const pricePatterns = [
        /"price"\s*:\s*(\d+(?:\.\d+)?)/,
        /price[:\s]+₹?\s*(\d{1,6}(?:,\d{3})*(?:\.\d{2})?)/i,
        /₹?\s*(\d{1,6}(?:,\d{3})*(?:\.\d{2})?)/,
        /(\d{1,6}(?:,\d{3})*(?:\.\d{2})?)\s*rupees?/i
      ];
      
      let price = null;
      for (const pattern of pricePatterns) {
        const match = text.match(pattern);
        if (match) {
          price = parseFloat(match[1].replace(/,/g, ''));
          if (price > 0 && price < 100000) {
            console.log('Extracted price from text:', price);
            break; // Reasonable price range
          }
        }
      }
      
      if (price) {
        priceData = {
          commodity: commodity,
          district: district,
          state: state,
          price: price,
          minPrice: Math.max(price - 100, Math.floor(price * 0.95)),
          maxPrice: price + 100,
          unit: 'Quintal',
          date: new Date().toISOString().split('T')[0]
        };
      } else {
        console.log('Could not extract price, using estimated price');
        // Use estimated price as last resort
        const estimatedPrice = getEstimatedPrice(commodity);
        priceData = {
          commodity: commodity,
          district: district,
          state: state,
          price: estimatedPrice,
          minPrice: estimatedPrice - 100,
          maxPrice: estimatedPrice + 100,
          unit: 'Quintal',
          date: new Date().toISOString().split('T')[0],
          source: 'estimated'
        };
      }
    }

    return priceData;
  } catch (error) {
    console.error('Error fetching price from Gemini:', error.message);
    if (error.response) {
      console.error('Gemini API error response:', error.response.status, error.response.data);
    }
    // Return estimated price on error
    const estimatedPrice = getEstimatedPrice(commodity);
    return {
      commodity: commodity,
      district: district,
      state: state,
      price: estimatedPrice,
      minPrice: estimatedPrice - 100,
      maxPrice: estimatedPrice + 100,
      unit: 'Quintal',
      date: new Date().toISOString().split('T')[0],
      source: 'estimated'
    };
  }
}

// @route   GET /api/market
// @desc    Get market prices for commodities using Gemini API
// @access  Private
router.get('/', protect, async (req, res) => {
  try {
    const { district, state, commodity } = req.query;
    console.log('Market API request:', { district, state, commodity });

    // If specific commodity and district provided, fetch from Gemini
    if (commodity && district) {
      console.log(`Fetching price for ${commodity} in ${district}`);
      const priceData = await getMarketPriceFromGemini(commodity, district, state || 'Tamil Nadu');
      
      if (priceData) {
        console.log('Price data received from Gemini:', priceData);
        return res.json({
          success: true,
          message: 'Market prices fetched from AI',
          data: [priceData],
          prices: [priceData] // For backward compatibility
        });
      } else {
        // Fallback: Return estimated price if Gemini fails
        console.log('Gemini failed, using estimated price');
        const estimatedPrice = getEstimatedPrice(commodity);
        const fallbackData = {
          commodity: commodity,
          district: district,
          state: state || 'Tamil Nadu',
          price: estimatedPrice,
          minPrice: estimatedPrice - 100,
          maxPrice: estimatedPrice + 100,
          unit: 'Quintal',
          date: new Date().toISOString().split('T')[0],
          source: 'estimated'
        };
        return res.json({
          success: true,
          message: 'Market prices (estimated) - AI service temporarily unavailable',
          data: [fallbackData],
          prices: [fallbackData]
        });
      }
    }

    // If no specific query, return list of common commodities with prices
    const commonCommodities = ['Rice', 'Wheat', 'Maize', 'Cotton', 'Tomato', 'Potato', 'Onion', 'Sugarcane', 'Chilli', 'Brinjal'];
    const searchCommodity = commodity || '';
    const searchDistrict = district || 'India';
    const searchState = state || 'Tamil Nadu';

    // Fetch prices for requested commodities or all common ones
    const commoditiesToFetch = searchCommodity 
      ? [searchCommodity] 
      : commonCommodities;

    const prices = [];
    
    // Fetch prices in parallel (limit to 5 to avoid rate limits)
    const fetchPromises = commoditiesToFetch.slice(0, 5).map(comm => 
      getMarketPriceFromGemini(comm, searchDistrict, searchState)
    );

    const results = await Promise.all(fetchPromises);
    
    results.forEach((priceData, index) => {
      if (priceData) {
        prices.push(priceData);
      } else {
        // Fallback to estimated prices if Gemini fails
        const basePrice = Math.floor(Math.random() * 2000) + 1500;
        prices.push({
          commodity: commoditiesToFetch[index],
          district: searchDistrict,
          state: searchState,
          price: basePrice,
          minPrice: basePrice - 100,
          maxPrice: basePrice + 100,
          unit: 'Quintal',
          date: new Date().toISOString().split('T')[0],
          source: 'estimated'
        });
      }
    });

    // If no commodity specified, add remaining commodities with estimated prices
    if (!searchCommodity && commoditiesToFetch.length > 5) {
      for (let i = 5; i < commoditiesToFetch.length; i++) {
        const basePrice = Math.floor(Math.random() * 2000) + 1500;
        prices.push({
          commodity: commoditiesToFetch[i],
          district: searchDistrict,
          state: searchState,
          price: basePrice,
          minPrice: basePrice - 100,
          maxPrice: basePrice + 100,
          unit: 'Quintal',
          date: new Date().toISOString().split('T')[0],
          source: 'estimated'
        });
      }
    }

    // Always return data, even if empty
    if (prices.length === 0) {
      // If no prices and no specific query, return sample data
      const sampleCommodities = ['Rice', 'Wheat', 'Maize', 'Cotton', 'Tomato'];
      prices.push(...sampleCommodities.map(comm => ({
        commodity: comm,
        district: searchDistrict,
        state: searchState,
        price: getEstimatedPrice(comm),
        minPrice: getEstimatedPrice(comm) - 100,
        maxPrice: getEstimatedPrice(comm) + 100,
        unit: 'Quintal',
        date: new Date().toISOString().split('T')[0],
        source: 'estimated'
      })));
    }

    console.log('Returning prices:', prices.length);
    res.json({
      success: true,
      message: prices.length > 0 ? 'Market prices fetched successfully' : 'No prices found',
      data: prices,
      prices: prices // For backward compatibility
    });
  } catch (error) {
    console.error('Market data fetch error:', error.message);
    res.status(500).json({
      success: false,
      message: 'Error fetching market data',
      error: error.message,
      data: [],
      prices: []
    });
  }
});

module.exports = router;

