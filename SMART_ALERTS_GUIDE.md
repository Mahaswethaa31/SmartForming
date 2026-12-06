# Smart Alerts System - Complete Guide

## Overview

The Smart Alerts system provides intelligent, automated notifications for 5 critical farming activities:

1. **🌱 Suitable Sowing Time** - Alerts when it's optimal to sow specific crops
2. **💧 Irrigation Schedule** - Reminds when crops need watering
3. **🌾 Next Fertilizer Date** - Notifies about upcoming fertilizer applications
4. **⚠️ Weather Threats** - Warns about extreme weather conditions
5. **💰 Price Rise Alerts** - Alerts when crop prices increase significantly

## How It Works

### Automatic Checks
- Alerts are checked automatically every 6 hours
- Checks run when you visit the Dashboard
- All alerts are stored in IndexedDB for offline access

### Alert Types

#### 1. Suitable Sowing Time
- **Trigger**: Current month matches optimal sowing period for your crops
- **Logic**: Based on crop-specific sowing calendar
- **Example**: "It's the perfect time to sow Rice. Optimal sowing window is now!"

#### 2. Irrigation Schedule
- **Trigger**: Days since last irrigation exceed crop-specific interval
- **Intervals**:
  - Rice: Every 3 days
  - Wheat: Every 7 days
  - Maize: Every 5 days
  - Cotton: Every 6 days
  - Tomato: Every 4 days
- **Example**: "Your Rice crop needs irrigation. It's been 5 days since last irrigation."

#### 3. Next Fertilizer Date
- **Trigger**: 2 days before or on scheduled fertilizer application date
- **Schedule**: Based on days after sowing
- **Example**: "Apply Urea (50 kg/acre) to your Rice crop in 2 days."

#### 4. Weather Threats
- **Extreme Heat**: Temperature > 40°C
- **Frost**: Temperature < 5°C
- **Heavy Rain**: Expected rainfall > 50mm
- **High Rain Probability**: > 80% chance
- **Strong Winds**: Wind speed > 15 m/s
- **Example**: "Heavy rainfall expected (60mm). Ensure proper drainage."

#### 5. Price Rise Alerts
- **Trigger**: Price increase exceeds threshold (default 5%)
- **Frequency**: Maximum once per 24 hours per crop
- **Example**: "Price alert: Rice price increased by 8.5% to ₹2,500/quintal. Good time to sell!"

## Setup & Configuration

### 1. Enable Notifications
- Go to **Profile → Notification Settings**
- Click "Request Permission" if not already granted
- Enable checkboxes for desired alert types

### 2. Configure Your Crops
- Go to **Profile**
- Add your favorite crops in "Favorite Crops" field
- Example: "Rice, Wheat, Tomato, Potato"

### 3. Set Location
- Go to **Profile**
- Enter your location coordinates (lat/lon)
- Or use **Weather** page auto-detect feature

### 4. Record Farming Activities
To get accurate alerts, record your activities:

```javascript
// Record sowing (when you sow a crop)
smartAlertsManager.recordSowing('Rice');

// Record irrigation (after irrigating)
smartAlertsManager.recordIrrigation('Rice');

// Record fertilizer application
smartAlertsManager.recordFertilizer('Rice', 'Urea');
```

## Testing Alerts

### Test Individual Alerts
1. Go to **Profile → Notification Settings**
2. Scroll to "Test Smart Alerts" section
3. Click individual test buttons:
   - Test Sowing
   - Test Irrigation
   - Test Fertilizer
   - Test Weather
   - Test Price

### Run All Checks
1. Go to **Profile → Notification Settings**
2. Click "Run All Smart Alerts Check"
3. System checks all conditions and sends notifications

### View Active Alerts
1. Go to **Dashboard**
2. View "Smart Alerts" panel at the top
3. See all current alerts with details

## Crop Calendars

### Sowing Calendar
| Crop | Optimal Months |
|------|----------------|
| Rice | Jun, Jul, Aug, Nov, Dec |
| Wheat | Oct, Nov, Dec |
| Maize | May, Jun, Jul |
| Cotton | Apr, May, Jun |
| Tomato | Jun, Jul, Aug, Sep, Oct |
| Potato | Oct, Nov, Dec, Jan |

### Fertilizer Schedule Examples

**Rice:**
- Day 20: Urea (50 kg/acre)
- Day 40: DAP (30 kg/acre)
- Day 60: Potash (25 kg/acre)

**Wheat:**
- Day 25: Urea (60 kg/acre)
- Day 50: DAP (40 kg/acre)

**Tomato:**
- Day 15: Urea (40 kg/acre)
- Day 30: NPK (45 kg/acre)
- Day 60: Potash (25 kg/acre)

## Customization

### Set Price Alert Threshold
```javascript
// Set custom threshold for price alerts (default 5%)
smartAlertsManager.setPriceAlertThreshold('Rice', 10); // Alert at 10% increase
```

### Modify Irrigation Intervals
Edit `frontend/src/utils/smartAlerts.js`:
```javascript
const IRRIGATION_SCHEDULE = {
  rice: 3, // Change to your preferred interval
  // ...
};
```

### Add New Crops
Edit `frontend/src/utils/smartAlerts.js`:
```javascript
const SOWING_CALENDAR = {
  yourCrop: { months: [1, 2, 3], name: 'Your Crop' },
  // ...
};
```

## API Integration

### Backend Endpoints Used
- `GET /api/weather` - For weather threat detection
- `GET /api/market` - For price alerts

### Data Storage
All farming data stored in IndexedDB:
- `farmingData` store:
  - `irrigation` - Last irrigation dates
  - `sowing` - Sowing dates
  - `fertilizer` - Fertilizer application dates
  - `priceAlerts` - Price alert thresholds and last alert times

## Troubleshooting

### Notifications Not Showing
1. Check browser notification permission (Profile → Notification Settings)
2. Ensure alerts are enabled in settings
3. Check browser console for errors

### Alerts Not Triggering
1. Verify crops are added in Profile
2. Check location is set (for weather alerts)
3. Ensure activities are recorded (sowing, irrigation dates)
4. Run manual check: "Run All Smart Alerts Check"

### Price Alerts Not Working
1. Check market API is configured
2. Verify crop names match market data
3. Check price alert threshold settings

## Best Practices

1. **Record Activities Promptly**: Record sowing, irrigation, and fertilizer applications immediately
2. **Keep Crops Updated**: Update favorite crops in Profile as you change crops
3. **Set Realistic Thresholds**: Adjust price alert thresholds based on your needs
4. **Check Dashboard Regularly**: View Smart Alerts panel for current status
5. **Test Before Relying**: Use test buttons to verify notifications work

## Future Enhancements

- [ ] Location-specific sowing calendars
- [ ] Soil-specific fertilizer recommendations
- [ ] Crop rotation alerts
- [ ] Pest and disease prevention alerts
- [ ] Market trend analysis
- [ ] Push notifications (server-side)
- [ ] SMS/Email fallback for critical alerts

## Support

For issues or questions:
1. Check browser console for errors
2. Verify all settings are configured
3. Test individual alert types
4. Check IndexedDB storage in DevTools

