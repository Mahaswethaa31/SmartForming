"""
Quick test script for disease detection
Usage: python test_disease_detection.py <image_path>
"""
import sys
import requests
import os

def test_disease_detection(image_path):
    """Test disease detection with an image"""
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return
    
    print(f"📸 Testing with image: {image_path}")
    print("")
    
    # Check service status
    try:
        response = requests.get("http://localhost:8003/health", timeout=5)
        print(f"✅ Service Status: {response.json()}")
    except Exception as e:
        print(f"❌ Service not available: {e}")
        print("   Make sure the disease detection service is running on port 8003")
        return
    
    # Test prediction
    try:
        print("🔄 Uploading image and detecting disease...")
        with open(image_path, 'rb') as f:
            files = {'file': (os.path.basename(image_path), f, 'image/jpeg')}
            response = requests.post(
                "http://localhost:8003/predict",
                files=files,
                timeout=60
            )
        
        if response.status_code == 200:
            result = response.json()
            print("")
            print("=" * 60)
            print("✅ DISEASE DETECTION RESULT")
            print("=" * 60)
            print(f"Disease: {result.get('label', 'Unknown')}")
            print(f"Confidence: {result.get('confidence', 0) * 100:.2f}%")
            print("")
            if result.get('explanation'):
                print(f"Explanation: {result['explanation']}")
                print("")
            if result.get('cureSteps'):
                print("Cure Steps:")
                for i, step in enumerate(result['cureSteps'], 1):
                    print(f"  {i}. {step}")
                print("")
            if result.get('recommendedPesticide'):
                print(f"Recommended Pesticide: {result['recommendedPesticide']}")
            if result.get('recommendedFertilizer'):
                print(f"Recommended Fertilizer: {result['recommendedFertilizer']}")
            print("=" * 60)
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Error during prediction: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_disease_detection.py <image_path>")
        print("Example: python test_disease_detection.py test_image.jpg")
        sys.exit(1)
    
    test_disease_detection(sys.argv[1])

