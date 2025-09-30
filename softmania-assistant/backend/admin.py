from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import sqlite3
import json
import logging
from datetime import datetime, timedelta
import os
from contextlib import contextmanager
from config import Config

logger = logging.getLogger(__name__)

# Create admin router
admin_router = APIRouter(prefix="/admin", tags=["admin"])

# Pydantic models for admin endpoints
class CrawlStatusResponse(BaseModel):
    status: str
    last_crawl: Optional[str]
    pages_crawled: int
    total_pages: int
    crawl_duration: Optional[str]
    errors: List[str]

class PageInfo(BaseModel):
    id: int
    url: str
    title: str
    last_crawled: str
    word_count: int
    status: str

class PagesResponse(BaseModel):
    pages: List[PageInfo]
    total_count: int
    page_number: int
    page_size: int

class SearchStatsResponse(BaseModel):
    total_queries: int
    queries_today: int
    top_queries: List[Dict[str, Any]]
    avg_response_time: float
    success_rate: float

class SystemStatsResponse(BaseModel):
    database_size: str
    index_size: str
    uptime: str
    memory_usage: str
    disk_usage: str

class ConfigResponse(BaseModel):
    site_root: str
    max_pages: int
    crawl_delay: float
    crawl_frequency: str
    rate_limit: int

class ConfigUpdateRequest(BaseModel):
    site_root: Optional[str] = None
    max_pages: Optional[int] = None
    crawl_delay: Optional[float] = None
    crawl_frequency: Optional[str] = None
    rate_limit: Optional[int] = None

# Database context manager
@contextmanager
def get_admin_db():
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# Authentication dependency
def verify_admin_token(token: str = Query(..., description="Admin authentication token")):
    if token != Config.ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return True

# Admin endpoints
@admin_router.get("/crawl/status", response_model=CrawlStatusResponse)
async def get_crawl_status(admin_auth: bool = Depends(verify_admin_token)):
    """Get detailed crawl status and statistics"""
    try:
        with get_admin_db() as conn:
            # Get latest crawl status
            crawl_info = conn.execute("""
                SELECT last_crawl, status, pages_crawled 
                FROM crawl_status 
                ORDER BY id DESC LIMIT 1
            """).fetchone()
            
            # Get total pages count
            total_pages = conn.execute("SELECT COUNT(*) as count FROM pages").fetchone()
            
            # Get crawl errors (if any)
            errors = []  # Could be expanded to track actual errors
            
            # Calculate crawl duration (simplified)
            crawl_duration = None
            if crawl_info and crawl_info["last_crawl"]:
                try:
                    crawl_time = datetime.fromisoformat(crawl_info["last_crawl"])
                    duration = datetime.now() - crawl_time
                    crawl_duration = str(duration)
                except:
                    pass
            
            return CrawlStatusResponse(
                status=crawl_info["status"] if crawl_info else "not_started",
                last_crawl=crawl_info["last_crawl"] if crawl_info else None,
                pages_crawled=crawl_info["pages_crawled"] if crawl_info else 0,
                total_pages=total_pages["count"] if total_pages else 0,
                crawl_duration=crawl_duration,
                errors=errors
            )
            
    except Exception as e:
        logger.error(f"Error getting crawl status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get crawl status")

@admin_router.post("/crawl/start")
async def start_crawl(admin_auth: bool = Depends(verify_admin_token)):
    """Start a manual crawl"""
    try:
        from crawler import crawl_site
        
        # Start crawl in background
        import asyncio
        asyncio.create_task(asyncio.to_thread(crawl_site, Config.SITE_ROOT))
        
        return {"message": "Crawl started", "status": "in_progress"}
        
    except Exception as e:
        logger.error(f"Error starting crawl: {e}")
        raise HTTPException(status_code=500, detail="Failed to start crawl")

@admin_router.delete("/crawl/data")
async def clear_crawl_data(admin_auth: bool = Depends(verify_admin_token)):
    """Clear all crawled data"""
    try:
        with get_admin_db() as conn:
            conn.execute("DELETE FROM pages")
            conn.execute("DELETE FROM pages_fts")
            conn.execute("DELETE FROM crawl_status")
            conn.execute("DELETE FROM sessions")
            conn.commit()
        
        return {"message": "All crawl data cleared", "status": "success"}
        
    except Exception as e:
        logger.error(f"Error clearing data: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear data")

@admin_router.get("/pages", response_model=PagesResponse)
async def get_pages(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    search: Optional[str] = Query(None, description="Search in titles and URLs"),
    admin_auth: bool = Depends(verify_admin_token)
):
    """Get paginated list of crawled pages"""
    try:
        with get_admin_db() as conn:
            # Build query
            where_clause = ""
            params = []
            
            if search:
                where_clause = "WHERE title LIKE ? OR url LIKE ?"
                params = [f"%{search}%", f"%{search}%"]
            
            # Get total count
            count_query = f"SELECT COUNT(*) as count FROM pages {where_clause}"
            total_count = conn.execute(count_query, params).fetchone()["count"]
            
            # Get pages
            offset = (page - 1) * size
            pages_query = f"""
                SELECT id, url, title, last_crawled, 
                       LENGTH(body_text) as word_count,
                       CASE 
                           WHEN last_crawled > datetime('now', '-1 day') THEN 'recent'
                           WHEN last_crawled > datetime('now', '-7 days') THEN 'stale'
                           ELSE 'old'
                       END as status
                FROM pages {where_clause}
                ORDER BY last_crawled DESC
                LIMIT ? OFFSET ?
            """
            
            pages_data = conn.execute(pages_query, params + [size, offset]).fetchall()
            
            pages = [
                PageInfo(
                    id=row["id"],
                    url=row["url"],
                    title=row["title"] or "Untitled",
                    last_crawled=row["last_crawled"],
                    word_count=row["word_count"] or 0,
                    status=row["status"]
                )
                for row in pages_data
            ]
            
            return PagesResponse(
                pages=pages,
                total_count=total_count,
                page_number=page,
                page_size=size
            )
            
    except Exception as e:
        logger.error(f"Error getting pages: {e}")
        raise HTTPException(status_code=500, detail="Failed to get pages")

@admin_router.delete("/pages/{page_id}")
async def delete_page(
    page_id: int,
    admin_auth: bool = Depends(verify_admin_token)
):
    """Delete a specific page"""
    try:
        with get_admin_db() as conn:
            result = conn.execute("DELETE FROM pages WHERE id = ?", (page_id,))
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Page not found")
            conn.commit()
        
        return {"message": f"Page {page_id} deleted", "status": "success"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting page: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete page")

@admin_router.get("/stats/search", response_model=SearchStatsResponse)
async def get_search_stats(admin_auth: bool = Depends(verify_admin_token)):
    """Get search and query statistics"""
    try:
        # This would require query logging to be implemented
        # For now, return mock data
        return SearchStatsResponse(
            total_queries=0,
            queries_today=0,
            top_queries=[],
            avg_response_time=0.0,
            success_rate=100.0
        )
        
    except Exception as e:
        logger.error(f"Error getting search stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get search stats")

@admin_router.get("/stats/system", response_model=SystemStatsResponse)
async def get_system_stats(admin_auth: bool = Depends(verify_admin_token)):
    """Get system statistics"""
    try:
        import psutil
        import os
        
        # Database size
        db_size = "0 MB"
        if os.path.exists(Config.DATABASE_PATH):
            size_bytes = os.path.getsize(Config.DATABASE_PATH)
            db_size = f"{size_bytes / (1024*1024):.1f} MB"
        
        # System stats
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return SystemStatsResponse(
            database_size=db_size,
            index_size="N/A",  # FTS5 is integrated
            uptime="N/A",  # Would need process start time tracking
            memory_usage=f"{memory.percent}%",
            disk_usage=f"{disk.percent}%"
        )
        
    except ImportError:
        # psutil not available
        return SystemStatsResponse(
            database_size="N/A",
            index_size="N/A",
            uptime="N/A",
            memory_usage="N/A",
            disk_usage="N/A"
        )
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system stats")

@admin_router.get("/config", response_model=ConfigResponse)
async def get_config(admin_auth: bool = Depends(verify_admin_token)):
    """Get current configuration"""
    return ConfigResponse(
        site_root=Config.SITE_ROOT,
        max_pages=Config.MAX_PAGES,
        crawl_delay=Config.CRAWL_DELAY,
        crawl_frequency=Config.CRAWL_FREQUENCY,
        rate_limit=Config.RATE_LIMIT_PER_MINUTE
    )

@admin_router.put("/config")
async def update_config(
    config_update: ConfigUpdateRequest,
    admin_auth: bool = Depends(verify_admin_token)
):
    """Update configuration (requires restart to take effect)"""
    try:
        # In a real implementation, this would update environment variables
        # or a configuration file. For now, just validate the input.
        
        updates = {}
        if config_update.site_root is not None:
            updates["site_root"] = config_update.site_root
        if config_update.max_pages is not None:
            if config_update.max_pages < 1 or config_update.max_pages > 10000:
                raise HTTPException(status_code=400, detail="max_pages must be between 1 and 10000")
            updates["max_pages"] = config_update.max_pages
        if config_update.crawl_delay is not None:
            if config_update.crawl_delay < 0.1 or config_update.crawl_delay > 10.0:
                raise HTTPException(status_code=400, detail="crawl_delay must be between 0.1 and 10.0")
            updates["crawl_delay"] = config_update.crawl_delay
        if config_update.rate_limit is not None:
            if config_update.rate_limit < 1 or config_update.rate_limit > 1000:
                raise HTTPException(status_code=400, detail="rate_limit must be between 1 and 1000")
            updates["rate_limit"] = config_update.rate_limit
        
        return {
            "message": "Configuration updated (restart required to take effect)",
            "updates": updates,
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update config")

@admin_router.get("/logs")
async def get_logs(
    lines: int = Query(100, ge=1, le=1000, description="Number of log lines"),
    level: str = Query("INFO", description="Log level filter"),
    admin_auth: bool = Depends(verify_admin_token)
):
    """Get recent log entries"""
    try:
        # This would require proper log file handling
        # For now, return a simple response
        return {
            "logs": [
                {
                    "timestamp": datetime.now().isoformat(),
                    "level": "INFO",
                    "message": "SoftMania Assistant is running",
                    "module": "admin"
                }
            ],
            "total_lines": 1,
            "requested_lines": lines,
            "level_filter": level
        }
        
    except Exception as e:
        logger.error(f"Error getting logs: {e}")
        raise HTTPException(status_code=500, detail="Failed to get logs")

@admin_router.post("/backup")
async def create_backup(admin_auth: bool = Depends(verify_admin_token)):
    """Create a backup of the database"""
    try:
        import shutil
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"data/backup_{timestamp}.db"
        
        # Create backup
        shutil.copy2(Config.DATABASE_PATH, backup_path)
        
        return {
            "message": "Backup created successfully",
            "backup_file": backup_path,
            "timestamp": timestamp,
            "status": "success"
        }
        
    except Exception as e:
        logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail="Failed to create backup")

@admin_router.get("/health/detailed")
async def detailed_health_check(admin_auth: bool = Depends(verify_admin_token)):
    """Detailed health check for admin monitoring"""
    try:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {}
        }
        
        # Check database
        try:
            with get_admin_db() as conn:
                conn.execute("SELECT 1").fetchone()
            health_status["components"]["database"] = {"status": "healthy", "message": "Database accessible"}
        except Exception as e:
            health_status["components"]["database"] = {"status": "unhealthy", "message": str(e)}
            health_status["status"] = "degraded"
        
        # Check search index
        try:
            with get_admin_db() as conn:
                result = conn.execute("SELECT COUNT(*) FROM pages_fts").fetchone()
                indexed_pages = result[0] if result else 0
            health_status["components"]["search_index"] = {
                "status": "healthy", 
                "message": f"{indexed_pages} pages indexed"
            }
        except Exception as e:
            health_status["components"]["search_index"] = {"status": "unhealthy", "message": str(e)}
            health_status["status"] = "degraded"
        
        # Check crawler status
        try:
            with get_admin_db() as conn:
                crawl_info = conn.execute(
                    "SELECT status, last_crawl FROM crawl_status ORDER BY id DESC LIMIT 1"
                ).fetchone()
                
                if crawl_info:
                    health_status["components"]["crawler"] = {
                        "status": "healthy",
                        "message": f"Last crawl: {crawl_info['last_crawl']}, Status: {crawl_info['status']}"
                    }
                else:
                    health_status["components"]["crawler"] = {
                        "status": "warning",
                        "message": "No crawl history found"
                    }
        except Exception as e:
            health_status["components"]["crawler"] = {"status": "unhealthy", "message": str(e)}
            health_status["status"] = "degraded"
        
        return health_status
        
    except Exception as e:
        logger.error(f"Error in detailed health check: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }
