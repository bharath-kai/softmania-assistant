import os
from typing import List

class Config:
    # Site configuration
    SITE_ROOT: str = os.getenv("SITE_ROOT", "https://splunk.softmania.in")
    CRAWL_FREQUENCY: str = os.getenv("CRAWL_FREQUENCY", "0 2 * * *")  # Daily at 2 AM
    
    # Database
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/assistant.db")
    
    # Security
    ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "admin-secret-token")
    
    # Crawler settings
    MAX_PAGES: int = int(os.getenv("MAX_PAGES", "1000"))
    CRAWL_DELAY: float = float(os.getenv("CRAWL_DELAY", "1.0"))
    USER_AGENT: str = "SoftMania Assistant Bot 1.0"
    
    # Response settings
    MAX_EXCERPT_LENGTH: int = 150
    DEFAULT_TOP_K: int = 5
    
    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
    
    # Allowed domains for crawling
    ALLOWED_DOMAINS: List[str] = [
        "splunk.softmania.in"
    ]
    
    # Response templates
    RESPONSE_TEMPLATES: List[str] = [
        "Hey! I found this on {title}: {excerpt} — see {url}. Want me to show more or find other pages?",
        "Sure — here's what I found on {title}: {excerpt}. Check out {url} for more details!",
        "Good question! According to {title}, {excerpt}. You can read more at {url}.",
        "Nice question! The site says: {excerpt} — from {title} at {url}.",
        "I saw this on {title}: {excerpt}. Here's the link: {url}. Need anything else?"
    ]
    
    # Refusal templates
    REFUSAL_TEMPLATES: List[str] = [
        "I'm sorry — I couldn't find that on the SoftMania site. Would you like me to search for courses, labs, or contact info?",
        "I don't have information about that from the SoftMania site. Want me to help you find course details or contact information?",
        "That's not something I found on the site. How about searching for Splunk training or lab information?"
    ]
