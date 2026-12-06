import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../utils/api';

const DiseaseDetection = () => {
  const { t } = useTranslation();
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result);
      };
      reader.readAsDataURL(selectedFile);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select an image');
      return;
    }

    setError('');
    setLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append('image', file);

    try {
      const response = await api.post('/ml/disease-detect', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });
      setResult(response.data);
    } catch (err) {
      console.error('Disease detection error:', err);
      const errorMessage = err.response?.data?.detail || err.response?.data?.message || err.message || 'Failed to detect disease. Please ensure the ML service is running.';
      setError(errorMessage);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-8">{t('disease.title')}</h1>
      
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {t('disease.uploadImage')}
            </label>
            <input
              type="file"
              accept="image/*"
              onChange={handleFileChange}
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
            />
          </div>
          {preview && (
            <div className="mt-4">
              <img src={preview} alt="Preview" className="max-w-full h-64 object-contain rounded" />
            </div>
          )}
          <button
            type="submit"
            disabled={loading || !file}
            className="w-full bg-primary-600 text-white py-2 px-4 rounded-md hover:bg-primary-700 disabled:opacity-50"
          >
            {loading ? 'Detecting...' : t('disease.detect')}
          </button>
        </form>
      </div>

      {error && (
        <div className={`border rounded-lg p-4 mb-4 ${
          error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be') 
            ? 'bg-yellow-50 border-yellow-300' 
            : 'bg-red-50 border-red-200'
        }`}>
          <div className="flex items-start">
            <div className="flex-shrink-0">
              {error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be') ? (
                <span className="text-2xl">⚠️</span>
              ) : (
                <span className="text-2xl">❌</span>
              )}
            </div>
            <div className="ml-3 flex-1">
              <p className={`font-semibold ${
                error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be')
                  ? 'text-yellow-800'
                  : 'text-red-800'
              }`}>
                {error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be') 
                  ? 'Invalid Image Warning' 
                  : 'Error'}
              </p>
              <p className={`mt-1 ${
                error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be')
                  ? 'text-yellow-700'
                  : 'text-red-700'
              }`}>
                {error.replace('⚠️ WARNING:', '').replace('Warning:', '').trim()}
              </p>
              {error.includes('⚠️') || error.includes('WARNING') || error.includes('does not appear to be') ? (
                <div className="mt-3 p-3 bg-yellow-100 rounded border border-yellow-200">
                  <p className="text-sm text-yellow-800 font-medium mb-1">📸 What to upload:</p>
                  <ul className="text-sm text-yellow-700 list-disc list-inside space-y-1">
                    <li>Clear image of a plant leaf (front or back)</li>
                    <li>Close-up of affected plant parts</li>
                    <li>Well-lit, in-focus photos</li>
                  </ul>
                  <p className="text-sm text-yellow-700 mt-2">❌ Do NOT upload: Photos of people, animals, objects, or non-plant images</p>
                </div>
              ) : (
                <p className="text-red-600 text-sm mt-2">Please try again or check if the ML service is running on port 8003.</p>
              )}
            </div>
          </div>
        </div>
      )}
      
      {result && (
        <div className="bg-white rounded-lg shadow-md p-6 notranslate">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">{t('disease.result')}</h2>
          <div className="space-y-4">
            <div className="p-4 bg-blue-50 rounded-lg">
              <div className="flex items-start justify-between mb-2">
                <p className="text-lg font-semibold text-primary-700">{result.label || result.disease}</p>
                {result.detection_method && (
                  <span className="text-xs bg-blue-200 text-blue-800 px-2 py-1 rounded">
                    {result.detection_method}
                  </span>
                )}
              </div>
              {result.confidence && (
                <p className="text-gray-600 mb-2">
                  {t('disease.confidence')}: <span className="font-semibold">{(result.confidence * 100).toFixed(2)}%</span>
                </p>
              )}
              {Array.isArray(result.top3) && result.top3.length > 0 && (
                <div className="mt-4">
                  <p className="text-sm font-semibold text-gray-700 mb-2">Top Predictions</p>
                  <div className="space-y-2">
                    {result.top3.map((prediction, idx) => (
                      <div
                        key={`${prediction.label}-${idx}`}
                        className={`flex items-center justify-between rounded-md px-3 py-2 text-sm ${
                          idx === 0 ? 'bg-green-100 text-green-800 font-semibold' : 'bg-gray-100 text-gray-700'
                        }`}
                      >
                        <span>{prediction.label?.replace(/___/g, ' - ').replace(/__/g, ' - ').replace(/_/g, ' ')}</span>
                        <span>{(prediction.confidence * 100).toFixed(2)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {result.severity && (
                <p className="text-gray-600 mb-2">
                  Severity: <span className={`font-semibold ${
                    result.severity === 'severe' ? 'text-red-600' : 
                    result.severity === 'moderate' ? 'text-yellow-600' : 
                    'text-green-600'
                  }`}>
                    {result.severity.charAt(0).toUpperCase() + result.severity.slice(1)}
                  </span>
                </p>
              )}
              {result.explanation && (
                <p className="text-gray-700 text-sm italic mt-2">{result.explanation}</p>
              )}
              {result.symptoms && result.symptoms.length > 0 && (
                <div className="mt-3">
                  <p className="text-sm font-semibold text-gray-700 mb-1">Observed Symptoms:</p>
                  <ul className="list-disc list-inside text-sm text-gray-600 space-y-1">
                    {result.symptoms.map((symptom, idx) => (
                      <li key={idx}>{symptom}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
            
            {result.cureSteps && (
              <div className="p-4 bg-green-50 rounded-lg">
                <h3 className="font-semibold text-lg mb-3 text-green-800">{t('disease.cureSteps')}</h3>
                <ol className="list-decimal list-inside space-y-2 text-gray-700">
                  {Array.isArray(result.cureSteps) ? (
                    result.cureSteps.map((step, idx) => (
                      <li key={idx} className="mb-1">{step}</li>
                    ))
                  ) : (
                    <li>{result.cureSteps}</li>
                  )}
                </ol>
              </div>
            )}
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {result.recommendedPesticide && (
                <div className="p-4 bg-yellow-50 rounded-lg">
                  <h3 className="font-semibold mb-2 text-yellow-800">{t('disease.pesticide')}</h3>
                  <p className="text-gray-700">{result.recommendedPesticide}</p>
                </div>
              )}
              {result.recommendedFertilizer && (
                <div className="p-4 bg-purple-50 rounded-lg">
                  <h3 className="font-semibold mb-2 text-purple-800">Recommended Fertilizer</h3>
                  <p className="text-gray-700">{result.recommendedFertilizer}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DiseaseDetection;

