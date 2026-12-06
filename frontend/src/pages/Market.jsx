import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../utils/api';

const Market = () => {
  const { t } = useTranslation();
  const [formData, setFormData] = useState({
    district: '',
    commodity: ''
  });
  const [prices, setPrices] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    setPrices(null);

    // Check if user is logged in
    const token = localStorage.getItem('token');
    if (!token) {
      setError('Please login to access market prices. Redirecting to login...');
      setTimeout(() => {
        window.location.href = '/login';
      }, 2000);
      setLoading(false);
      return;
    }

    try {
      const response = await api.get('/api/market', {
        params: {
          district: formData.district,
          commodity: formData.commodity
        }
      });
      console.log('Market API response:', response.data);
      
      // Ensure we have data structure
      if (response.data) {
        setPrices(response.data);
        setError('');
      } else {
        setError('Invalid response from server');
      }
    } catch (err) {
      console.error('Market API error:', err);
      let errorMessage = 'Failed to fetch market prices';
      
      if (err.code === 'ERR_NETWORK' || err.message === 'Network Error') {
        errorMessage = 'Network Error: Unable to connect to the server. Please check if the backend is running on port 5001.';
      } else if (err.response?.status === 401) {
        errorMessage = 'Authentication required. Please login again.';
        localStorage.removeItem('token');
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
      } else if (err.response) {
        errorMessage = err.response.data?.message || `Server Error: ${err.response.status} ${err.response.statusText}`;
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(errorMessage);
      setPrices(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-8">{t('market.title')}</h1>
      
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('market.district')}
              </label>
              <input
                type="text"
                name="district"
                value={formData.district}
                onChange={handleChange}
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                placeholder="Enter district name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('market.commodity')}
              </label>
              <input
                type="text"
                name="commodity"
                value={formData.commodity}
                onChange={handleChange}
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
                placeholder="e.g., Wheat, Rice"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-primary-600 text-white py-2 px-4 rounded-md hover:bg-primary-700 disabled:opacity-50"
          >
            {loading ? 'Loading...' : t('market.search')}
          </button>
        </form>
      </div>

      {error && (
        <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      {prices && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">Market Prices</h2>
          {prices.message && (
            <div className={`mb-4 p-3 rounded ${
              prices.message.includes('successfully') ? 'bg-green-50 text-green-800' : 
              prices.message.includes('AI') ? 'bg-blue-50 text-blue-800' : 
              'bg-yellow-50 text-yellow-800'
            }`}>
              <p className="text-sm font-medium">{prices.message}</p>
            </div>
          )}
          {(prices.data && prices.data.length > 0) || (prices.prices && prices.prices.length > 0) ? (
            <div className="space-y-4">
              {(prices.data || prices.prices || []).map((item, idx) => (
                <div key={idx} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="font-semibold text-lg text-gray-900 mb-1">{item.commodity}</h3>
                      <p className="text-gray-600 text-sm mb-2">
                        {item.district}{item.state ? `, ${item.state}` : ''}
                      </p>
                      <div className="flex items-center gap-4">
                        <div>
                          <p className="text-xs text-gray-500 mb-1">Price per {item.unit || 'Quintal'}</p>
                          <p className="text-xl font-bold text-primary-600">
                            ₹{item.price?.toLocaleString() || item.modalPrice?.toLocaleString() || 'N/A'}
                          </p>
                        </div>
                        {item.minPrice && item.maxPrice && (
                          <div>
                            <p className="text-xs text-gray-500 mb-1">Price Range</p>
                            <p className="text-sm text-gray-700">
                              ₹{item.minPrice.toLocaleString()} - ₹{item.maxPrice.toLocaleString()}
                            </p>
                          </div>
                        )}
                        {item.change_percent !== undefined && (
                          <div>
                            <p className="text-xs text-gray-500 mb-1">Change</p>
                            <p className={`text-sm font-semibold ${
                              item.change_percent >= 0 ? 'text-green-600' : 'text-red-600'
                            }`}>
                              {item.change_percent >= 0 ? '+' : ''}{item.change_percent.toFixed(2)}%
                            </p>
                          </div>
                        )}
                      </div>
                      <p className="text-gray-500 text-xs mt-2">
                        Date: {item.date || new Date().toISOString().split('T')[0]}
                        {item.source === 'estimated' && <span className="ml-2 text-yellow-600">(Estimated)</span>}
                        {!item.source && <span className="ml-2 text-green-600">(AI Fetched)</span>}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <p className="text-gray-600 mb-2">{prices.message || 'No data available'}</p>
              <p className="text-gray-500 text-sm">Try searching with a specific commodity and district</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Market;

