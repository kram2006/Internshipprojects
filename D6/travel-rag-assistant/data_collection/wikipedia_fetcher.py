"""
Wikipedia data fetcher for travel destinations
"""
import wikipediaapi
import os
from typing import List, Dict
from tqdm import tqdm
import time

class WikipediaTravelFetcher:
    """Fetch travel destination data from Wikipedia"""
    
    def __init__(self, language='en', user_agent='TravelRAGAssistant/1.0'):
        """Initialize Wikipedia API client"""
        self.wiki = wikipediaapi.Wikipedia(
            user_agent=user_agent,
            language=language,
            extract_format=wikipediaapi.ExtractFormat.WIKI
        )
        
    def fetch_destination(self, destination_name: str) -> Dict[str, str]:
        """
        Fetch a single travel destination article
        
        Args:
            destination_name: Name of the destination (e.g., "Tokyo", "Paris")
            
        Returns:
            Dictionary with title, summary, and full text
        """
        page = self.wiki.page(destination_name)
        
        if not page.exists():
            print(f"⚠️  Page '{destination_name}' does not exist")
            return None
            
        # Extract relevant sections
        content = self._extract_travel_info(page)
        
        return {
            'title': page.title,
            'summary': page.summary,
            'content': content,
            'url': page.fullurl
        }
    
    def _extract_travel_info(self, page) -> str:
        """Extract travel-relevant sections from Wikipedia page"""
        relevant_sections = [
            'Geography', 'Climate', 'Tourism', 'Culture', 
            'History', 'Economy', 'Transportation', 'Demographics',
            'Attractions', 'Food', 'Hotels', 'Getting around'
        ]
        
        text_parts = [page.summary]
        
        for section in page.sections:
            if any(keyword.lower() in section.title.lower() 
                   for keyword in relevant_sections):
                text_parts.append(f"\n## {section.title}\n{section.text}")
                
        return "\n".join(text_parts)
    
    def fetch_multiple_destinations(self, 
                                   destinations: List[str], 
                                   output_dir: str = './documents') -> int:
        """
        Fetch multiple destination articles and save to files
        
        Args:
            destinations: List of destination names
            output_dir: Directory to save text files
            
        Returns:
            Number of successfully fetched destinations
        """
        os.makedirs(output_dir, exist_ok=True)
        success_count = 0
        
        print(f"📥 Fetching {len(destinations)} destinations from Wikipedia...")
        
        for dest in tqdm(destinations):
            try:
                data = self.fetch_destination(dest)
                
                if data:
                    # Save to file
                    filename = f"{dest.lower().replace(' ', '_')}.txt"
                    filepath = os.path.join(output_dir, filename)
                    
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(f"Title: {data['title']}\n")
                        f.write(f"URL: {data['url']}\n\n")
                        f.write(f"Summary:\n{data['summary']}\n\n")
                        f.write(f"Content:\n{data['content']}")
                    
                    success_count += 1
                    
                # Be nice to Wikipedia servers
                time.sleep(0.5)
                
            except Exception as e:
                print(f"❌ Error fetching {dest}: {str(e)}")
                continue
        
        print(f"✅ Successfully fetched {success_count}/{len(destinations)} destinations")
        return success_count

# Popular travel destinations to fetch
POPULAR_DESTINATIONS = [
    # Asia
    "Tokyo", "Kyoto", "Bangkok","Hong Kong", 
    "Dubai", "Mumbai", "Delhi",
    
    # Europe
    "Paris", "London", "Rome", "Barcelona", "Amsterdam"
]
