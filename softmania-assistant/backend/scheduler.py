import schedule
import time
import logging
from crawler import crawl_site
from config import Config

logger = logging.getLogger(__name__)

def scheduled_crawl():
    """Function to run scheduled crawls"""
    try:
        logger.info("Starting scheduled crawl")
        result = crawl_site()
        logger.info(f"Scheduled crawl completed: {result}")
    except Exception as e:
        logger.error(f"Scheduled crawl failed: {e}")

def run_scheduler():
    """Run the crawler scheduler"""
    logger.info("Starting crawler scheduler")
    
    # Parse cron-like schedule (simplified)
    # Default: "0 2 * * *" (daily at 2 AM)
    schedule.every().day.at("02:00").do(scheduled_crawl)
    
    # Also allow manual trigger every hour for testing
    schedule.every().hour.do(lambda: logger.info("Scheduler heartbeat"))
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_scheduler()
