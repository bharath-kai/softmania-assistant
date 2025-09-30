import requests
from bs4 import BeautifulSoup
import sqlite3
import time
import logging
from urllib.parse import urljoin, urlparse
from typing import Set, List, Dict, Optional
import json
from datetime import datetime
import re
from config import Config

logger = logging.getLogger(__name__)

class SoftManiaCrawler:
    def __init__(self, site_root: str, database_path: str):
        self.site_root = site_root
        self.database_path = database_path
        self.visited_urls: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': Config.USER_AGENT
        })
        
    def crawl_site(self) -> Dict[str, int]:
        """Main crawling function"""
        logger.info(f"Starting crawl of {self.site_root}")
        
        # Update crawl status
        self._update_crawl_status("in_progress", 0)
        
        try:
            # Start crawling from the root
            pages_crawled = self._crawl_recursive(self.site_root, max_depth=3)
            
            # Update crawl status
            self._update_crawl_status("completed", pages_crawled)
            
            logger.info(f"Crawl completed. Pages crawled: {pages_crawled}")
            return {"status": "completed", "pages_crawled": pages_crawled}
            
        except Exception as e:
            logger.error(f"Crawl failed: {e}")
            self._update_crawl_status("failed", len(self.visited_urls))
            raise
    
    def _crawl_recursive(self, url: str, depth: int = 0, max_depth: int = 3) -> int:
        """Recursively crawl pages"""
        if depth > max_depth or url in self.visited_urls:
            return 0
        
        if len(self.visited_urls) >= Config.MAX_PAGES:
            logger.info(f"Reached maximum pages limit: {Config.MAX_PAGES}")
            return 0
        
        # Check if URL is allowed
        if not self._is_allowed_url(url):
            return 0
        
        self.visited_urls.add(url)
        
        try:
            # Fetch page
            page_data = self._fetch_page(url)
            if not page_data:
                return 0
            
            # Save to database
            self._save_page(page_data)
            
            pages_crawled = 1
            
            # Find and crawl linked pages
            for link_url in page_data.get("links", []):
                if link_url not in self.visited_urls:
                    time.sleep(Config.CRAWL_DELAY)  # Rate limiting
                    pages_crawled += self._crawl_recursive(link_url, depth + 1, max_depth)
            
            return pages_crawled
            
        except Exception as e:
            logger.error(f"Error crawling {url}: {e}")
            return 0
    
    def _fetch_page(self, url: str) -> Optional[Dict]:
        """Fetch and parse a single page"""
        try:
            logger.info(f"Fetching: {url}")
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer"]):
                script.decompose()
            
            # Extract page data
            page_data = {
                "url": url,
                "title": self._extract_title(soup),
                "headings": self._extract_headings(soup),
                "body_text": self._extract_body_text(soup),
                "links": self._extract_links(soup, url),
                "last_crawled": datetime.now().isoformat()
            }
            
            return page_data
            
        except requests.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing {url}: {e}")
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        # Fallback to h1
        h1_tag = soup.find('h1')
        if h1_tag:
            return h1_tag.get_text().strip()
        
        return "SoftMania Page"
    
    def _extract_headings(self, soup: BeautifulSoup) -> str:
        """Extract all headings (h1-h6)"""
        headings = []
        for i in range(1, 7):
            for heading in soup.find_all(f'h{i}'):
                text = heading.get_text().strip()
                if text:
                    headings.append(text)
        
        return json.dumps(headings)
    
    def _extract_body_text(self, soup: BeautifulSoup) -> str:
        """Extract main body text"""
        # Remove unwanted elements
        for element in soup(['nav', 'footer', 'aside', 'header']):
            element.decompose()
        
        # Get text from main content areas
        main_content = soup.find('main') or soup.find('div', class_=re.compile(r'content|main'))
        
        if main_content:
            text = main_content.get_text()
        else:
            text = soup.get_text()
        
        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract internal links"""
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)
            
            # Only include internal links
            if self._is_allowed_url(absolute_url) and absolute_url not in links:
                links.append(absolute_url)
        
        return links[:50]  # Limit number of links per page
    
    def _is_allowed_url(self, url: str) -> bool:
        """Check if URL is allowed for crawling"""
        try:
            parsed = urlparse(url)
            
            # Check domain
            if not any(domain in parsed.netloc for domain in Config.ALLOWED_DOMAINS):
                return False
            
            # Skip certain file types
            skip_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', 
                             '.zip', '.rar', '.tar', '.gz', '.jpg', '.jpeg', '.png', '.gif']
            
            if any(parsed.path.lower().endswith(ext) for ext in skip_extensions):
                return False
            
            # Skip fragments and certain query parameters
            if '#' in url and not parsed.fragment.startswith('/'):
                return False
            
            return True
            
        except Exception:
            return False
    
    def _save_page(self, page_data: Dict):
        """Save page data to database"""
        try:
            conn = sqlite3.connect(self.database_path)
            
            # Insert or update page
            conn.execute("""
                INSERT OR REPLACE INTO pages (url, title, headings, body_text, last_crawled)
                VALUES (?, ?, ?, ?, ?)
            """, (
                page_data["url"],
                page_data["title"],
                page_data["headings"],
                page_data["body_text"],
                page_data["last_crawled"]
            ))
            
            conn.commit()
            conn.close()
            
            logger.debug(f"Saved page: {page_data['title']}")
            
        except Exception as e:
            logger.error(f"Error saving page {page_data['url']}: {e}")
    
    def _update_crawl_status(self, status: str, pages_crawled: int):
        """Update crawl status in database"""
        try:
            conn = sqlite3.connect(self.database_path)
            
            conn.execute("""
                INSERT OR REPLACE INTO crawl_status (id, last_crawl, status, pages_crawled)
                VALUES (1, ?, ?, ?)
            """, (datetime.now().isoformat(), status, pages_crawled))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating crawl status: {e}")

# Main crawl function for use by API
def crawl_site(site_root: str = None) -> Dict[str, int]:
    """Main function to crawl the site"""
    if not site_root:
        site_root = Config.SITE_ROOT
    
    crawler = SoftManiaCrawler(site_root, Config.DATABASE_PATH)
    return crawler.crawl_site()

# CLI interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="SoftMania Site Crawler")
    parser.add_argument("--site-root", default=Config.SITE_ROOT, help="Site root URL to crawl")
    parser.add_argument("--database", default=Config.DATABASE_PATH, help="Database path")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    crawler = SoftManiaCrawler(args.site_root, args.database)
    result = crawler.crawl_site()
    
    print(f"Crawl completed: {result}")
