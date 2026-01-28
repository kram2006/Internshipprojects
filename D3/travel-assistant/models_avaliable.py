from google import genai
import os
from dotenv import load_dotenv

# Load .env
load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in .env")

# Initialize client
client = genai.Client(api_key=API_KEY)

# Fetch all available models
models = client.models.list()

print("Available Gemini / Google GenAI Models:")
print("----------------------------------------")

for m in models:
    print(m.name)
