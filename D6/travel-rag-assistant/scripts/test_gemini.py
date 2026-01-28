"""
Test Gemini API connection and available models
"""
import google.generativeai as genai
from config import get_settings

settings = get_settings()

# Configure Gemini
genai.configure(api_key=settings.GOOGLE_API_KEY)

print("🔍 Testing Gemini API Connection\n")

# List available models
print("📋 Available Gemini Models:")
for model in genai.list_models():
    if 'generateContent' in model.supported_generation_methods:
        print(f"  - {model.name}")

# Test with Gemini 2.0 Flash
print("\n🧪 Testing Gemini 2.0 Flash...")
try:
    model = genai.GenerativeModel('gemini-2.0-flash-exp')
    response = model.generate_content("Say hello!")
    print(f"✅ Success! Response: {response.text[:50]}...")
except Exception as e:
    print(f"❌ Error with gemini-2.0-flash-exp: {e}")
    print("\n🔄 Trying alternative model names...")
    
    for model_name in ['gemini-2.0-flash', 'gemini-2.0-flash-latest', 'gemini-1.5-flash']:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content("Say hello!")
            print(f"✅ {model_name} works! Response: {response.text[:50]}...")
            print(f"\n💡 Use this model name in rag_pipeline.py: '{model_name}'")
            break
        except Exception as e:
            print(f"❌ {model_name}: {e}")
