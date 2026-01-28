"""
Travel Dataset Generator - Wikipedia Edition
Uses Wikipedia API (100% FREE, unlimited) to extract travel information
NO GEMINI API CALLS NEEDED!
"""

import requests
import json
import re
from time import sleep

# Target countries (10 countries)
TARGET_COUNTRIES = [
    "Japan", "India", "United States", "France", "Thailand",
    "Australia", "United Arab Emirates", "United Kingdom", "Germany", "Singapore"
]

# REST Countries API (100% FREE, no auth needed)
REST_COUNTRIES_BASE = "https://restcountries.com/v3.1"

# Wikipedia API (100% FREE, unlimited)
WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"

def get_country_info(country_name):
    """Fetch basic country info from REST Countries API"""
    try:
        url = f"{REST_COUNTRIES_BASE}/name/{country_name}"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()[0]
            return {
                "name": data.get("name", {}).get("common", country_name),
                "capital": data.get("capital", [""])[0] if data.get("capital") else "",
                "region": data.get("region", ""),
                "currencies": list(data.get("currencies", {}).keys()),
                "languages": list(data.get("languages", {}).values()),
                "code": data.get("cca2", "")
            }
    except Exception as e:
        print(f"Error fetching {country_name}: {e}")
    return None

def extract_wikipedia_content(page_title):
    """Fetch Wikipedia page content"""
    params = {
        "action": "query",
        "prop": "extracts",
        "exintro": False,  # Get full content
        "explaintext": True,  # Plain text
        "titles": page_title,
        "format": "json"
    }
    
    try:
        response = requests.get(WIKIPEDIA_API, params=params)
        data = response.json()
        pages = data.get("query", {}).get("pages", {})
        
        for page_id, page_data in pages.items():
            if page_id != "-1":  # Page exists
                return page_data.get("extract", "")
    except Exception as e:
        print(f"    ⚠️  Wikipedia error: {e}")
    
    return ""

def extract_sections(text, keywords, max_words=150):
    """Extract relevant sections based on keywords"""
    sentences = text.split('. ')
    relevant = []
    
    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(keyword in sentence_lower for keyword in keywords):
            relevant.append(sentence.strip())
            if len(' '.join(relevant).split()) >= max_words:
                break
    
    result = '. '.join(relevant)
    if result and not result.endswith('.'):
        result += '.'
    
    # Limit to ~150 words
    words = result.split()
    if len(words) > 150:
        result = ' '.join(words[:150]) + '...'
    
    return result if result else f"Travel information is available for this destination."

def generate_visa_document(country_info):
    """Generate visa document from Wikipedia"""
    print(f"    📖 Fetching from Wikipedia: Visa requirements for {country_info['name']}")
    
    # Try multiple Wikipedia pages
    pages_to_try = [
        f"Visa requirements for Indian citizens",
        f"Visa policy of {country_info['name']}",
        f"Tourism in {country_info['name']}"
    ]
    
    for page_title in pages_to_try:
        content = extract_wikipedia_content(page_title)
        if content:
            # Extract visa-related sections
            keywords = [
                "visa", "indian", "entry", "permit", "requirements", 
                "passport", "application", "embassy", "consulate",
                country_info['name'].lower()
            ]
            text = extract_sections(content, keywords, max_words=150)
            if len(text) > 50:
                return text
    
    # Fallback content
    return f"Indian citizens planning to visit {country_info['name']} should check current visa requirements with the {country_info['name']} embassy or consulate. Requirements may vary based on purpose of visit, duration of stay, and passport validity. Travelers should apply well in advance and ensure all required documentation is complete."

def generate_laws_document(country_info):
    """Generate laws document from Wikipedia"""
    print(f"    📖 Fetching from Wikipedia: Laws in {country_info['name']}")
    
    pages_to_try = [
        f"Law of {country_info['name']}",
        f"Tourism in {country_info['name']}",
        f"{country_info['name']}"
    ]
    
    for page_title in pages_to_try:
        content = extract_wikipedia_content(page_title)
        if content:
            keywords = [
                "law", "legal", "regulation", "prohibited", "illegal",
                "penalty", "fine", "arrest", "drug", "alcohol",
                "customs", "restriction", "offense"
            ]
            text = extract_sections(content, keywords, max_words=150)
            if len(text) > 50:
                return text
    
    return f"Travelers to {country_info['name']} should familiarize themselves with local laws and regulations. This includes restrictions on prohibited items, customs regulations, and local legal requirements. Respect for local laws is essential, and violations can result in serious penalties including fines, detention, or deportation."

def generate_culture_document(country_info):
    """Generate culture document from Wikipedia"""
    print(f"    📖 Fetching from Wikipedia: Culture of {country_info['name']}")
    
    pages_to_try = [
        f"Culture of {country_info['name']}",
        f"Etiquette in {country_info['name']}",
        f"{country_info['name']}"
    ]
    
    for page_title in pages_to_try:
        content = extract_wikipedia_content(page_title)
        if content:
            keywords = [
                "culture", "etiquette", "custom", "tradition", "greeting",
                "dress", "food", "dining", "tipping", "礼", "respect",
                "religious", "ceremony", "festival", "behavior"
            ]
            text = extract_sections(content, keywords, max_words=150)
            if len(text) > 50:
                return text
    
    return f"Understanding and respecting local culture in {country_info['name']} enhances the travel experience. Visitors should be mindful of local customs, dress codes, dining etiquette, and social norms. Showing respect for cultural traditions and religious practices is appreciated and helps create positive interactions with local communities."

def generate_tips_document(country_info):
    """Generate tips document from Wikipedia"""
    print(f"    📖 Fetching from Wikipedia: Travel tips for {country_info['name']}")
    
    pages_to_try = [
        f"Tourism in {country_info['name']}",
        f"Transport in {country_info['name']}",
        f"{country_info['name']}"
    ]
    
    for page_title in pages_to_try:
        content = extract_wikipedia_content(page_title)
        if content:
            keywords = [
                "transport", "travel", "tourist", "currency", "language",
                "airport", "train", "taxi", "hotel", "safety",
                "communication", "internet", "money", "payment"
            ]
            text = extract_sections(content, keywords, max_words=150)
            if len(text) > 50:
                return text
    
    capital = country_info['capital']
    currencies = ', '.join(country_info['currencies']) if country_info['currencies'] else "local currency"
    languages = ', '.join(country_info['languages'][:2]) if country_info['languages'] else "local language"
    
    return f"When traveling to {country_info['name']}, consider these practical tips. The capital city is {capital}. Local currency is {currencies}. Primary languages include {languages}. Familiarize yourself with local transportation options, currency exchange facilities, and connectivity services. Research accommodation options and book in advance during peak seasons."

def generate_full_dataset():
    """Generate complete travel dataset with all countries and categories"""
    
    print("🚀 Starting Travel Dataset Generation (Wikipedia API)...\n")
    print("✅ 100% FREE - No API keys needed!\n")
    
    documents = []
    doc_id = 1
    
    category_functions = {
        "visa": generate_visa_document,
        "laws": generate_laws_document,
        "culture": generate_culture_document,
        "tips": generate_tips_document
    }
    
    for country_name in TARGET_COUNTRIES:
        print(f"📍 Processing: {country_name}")
        
        # Get country info from REST Countries API
        country_info = get_country_info(country_name)
        if not country_info:
            print(f"  ⚠️  Skipping {country_name} - API error\n")
            continue
        
        print(f"  ✓ Fetched country info from REST Countries API")
        
        # Generate documents for each category
        for category, func in category_functions.items():
            text = func(country_info)
            
            doc = {
                "id": f"{country_info['code'].lower()}-{category}-{doc_id:03d}",
                "country": country_info['name'],
                "category": category,
                "title": f"{category.capitalize()} information for {country_info['name']}",
                "text": text,
                "metadata": {
                    "capital": country_info['capital'],
                    "region": country_info['region'],
                    "currencies": country_info['currencies'],
                    "languages": country_info['languages']
                }
            }
            
            documents.append(doc)
            doc_id += 1
            
            # Small delay to be respectful to Wikipedia
            sleep(0.5)
        
        print(f"  ✅ Completed {country_name} (4 documents)\n")
    
    print(f"\n🎉 Generation Complete! Created {len(documents)} documents\n")
    
    return documents

def save_dataset(documents, format='json'):
    """Save dataset to file"""
    
    if format == 'json':
        output_file = 'data/travel_documents.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
    
    elif format == 'python':
        output_file = 'travel_data.py'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# Auto-generated travel documents dataset\n")
            f.write("# Generated using REST Countries API + Wikipedia API\n\n")
            f.write("TRAVEL_DOCUMENTS = ")
            f.write(json.dumps(documents, indent=4, ensure_ascii=False))
    
    print(f"💾 Saved to: {output_file}")
    print(f"📊 Total documents: {len(documents)}")
    print(f"🌍 Countries covered: {len(set(d['country'] for d in documents))}")
    print(f"📂 Categories: visa, laws, culture, tips")

if __name__ == "__main__":
    print("="*60)
    print("  Travel Dataset Generator - Wikipedia Edition")
    print("  100% FREE APIs - No authentication required!")
    print("="*60)
    print()
    
    # Generate dataset
    documents = generate_full_dataset()
    
    # Save in both formats
    save_dataset(documents, format='json')
    save_dataset(documents, format='python')
    
    print("\n✅ Dataset generation successful!")
    print("📁 Files created:")
    print("   - data/travel_documents.json (for FILE_PATH in .env)")
    print("   - travel_data.py (for direct import)")
    print("\n🎉 Ready to use for RAG pipeline!")
