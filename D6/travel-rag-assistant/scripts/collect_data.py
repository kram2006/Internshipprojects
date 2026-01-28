"""
Script to collect travel destination data from Wikipedia
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_collection.wikipedia_fetcher import WikipediaTravelFetcher, POPULAR_DESTINATIONS
from config import get_settings

def main():
    settings = get_settings()
    
    fetcher = WikipediaTravelFetcher(
        language='en',
        user_agent='TravelRAGAssistant/1.0 (educational-project@example.com)'
    )
    
    print("🌍 Travel Destination Data Collection")
    print("=" * 50)
    
    # Fetch destinations
    success_count = fetcher.fetch_multiple_destinations(
        destinations=POPULAR_DESTINATIONS,
        output_dir=settings.RAG_FOLDER
    )
    
    print(f"\n✨ Data collection complete!")
    print(f"📁 Files saved to: {settings.RAG_FOLDER}")
    print(f"📊 Total files: {success_count}")

if __name__ == "__main__":
    main()
