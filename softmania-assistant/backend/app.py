from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import sqlite3
import json
import logging
from datetime import datetime
import os
from contextlib import contextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SoftMania Assistant API", version="1.0.0")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "admin-secret-token")
DATABASE_PATH = "data/assistant.db"
SITE_ROOT = os.getenv("SITE_ROOT", "https://splunk.softmania.in")

# Pydantic models
class QueryRequest(BaseModel):
    q: str
    session_id: Optional[str] = None
    top_k: int = 5

class SupportingPassage(BaseModel):
    url: str
    title: str
    excerpt: str

class QueryResponse(BaseModel):
    answers: List[Dict[str, Any]]
    followup: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    timestamp: str

class InfoResponse(BaseModel):
    crawler_status: str
    last_crawl_time: Optional[str]
    indexed_pages: int
    site_root: str

# Database context manager
@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# Initialize database
def init_db():
    os.makedirs("data", exist_ok=True)
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT,
                headings TEXT,
                body_text TEXT,
                last_crawled TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS crawl_status (
                id INTEGER PRIMARY KEY,
                last_crawl TIMESTAMP,
                status TEXT,
                pages_crawled INTEGER DEFAULT 0
            );
            
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                context TEXT
            );
            
            CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts USING fts5(
                url, title, headings, body_text, content='pages', content_rowid='id'
            );
            
            -- Triggers to keep FTS in sync
            CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
                INSERT INTO pages_fts(rowid, url, title, headings, body_text) 
                VALUES (new.id, new.url, new.title, new.headings, new.body_text);
            END;
            
            CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
                INSERT INTO pages_fts(pages_fts, rowid, url, title, headings, body_text) 
                VALUES('delete', old.id, old.url, old.title, old.headings, old.body_text);
            END;
            
            CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
                INSERT INTO pages_fts(pages_fts, rowid, url, title, headings, body_text) 
                VALUES('delete', old.id, old.url, old.title, old.headings, old.body_text);
                INSERT INTO pages_fts(rowid, url, title, headings, body_text) 
                VALUES (new.id, new.url, new.title, new.headings, new.body_text);
            END;
        """)
        conn.commit()

# Authentication dependency
def verify_admin_token(token: str):
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return True

from search import search_pages
from response_engine import generate_response_with_templates

from admin import admin_router
app.include_router(admin_router)

# API Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat()
    )

@app.get("/v1/info", response_model=InfoResponse)
async def get_info():
    with get_db() as conn:
        # Get crawl status
        crawl_info = conn.execute(
            "SELECT last_crawl, status, pages_crawled FROM crawl_status ORDER BY id DESC LIMIT 1"
        ).fetchone()
        
        # Get page count
        page_count = conn.execute("SELECT COUNT(*) as count FROM pages").fetchone()
        
        return InfoResponse(
            crawler_status=crawl_info["status"] if crawl_info else "not_started",
            last_crawl_time=crawl_info["last_crawl"] if crawl_info else None,
            indexed_pages=page_count["count"] if page_count else 0,
            site_root=SITE_ROOT
        )

@app.post("/v1/query", response_model=QueryResponse)
async def query_assistant(request: QueryRequest):
    if not request.q.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        # Search for relevant passages
        passages = search_passages(request.q, request.top_k)
        
        # Get session context if available
        session_context = get_session_context(request.session_id) if request.session_id else None
        
        # Generate response using template engine
        response_text, followup = generate_response_with_templates(
            request.q, passages, session_context
        )
        
        # Update session context
        if request.session_id:
            update_session_context(request.session_id, request.q, response_text)
        
        # Determine confidence
        confidence = "High" if len(passages) >= 2 else "Medium" if passages else "Low"
        
        return QueryResponse(
            answers=[{
                "text": response_text,
                "supporting_passages": [
                    SupportingPassage(
                        url=p["url"],
                        title=p["title"],
                        excerpt=p["excerpt"]
                    ) for p in passages[:3]
                ],
                "confidence_rule": confidence
            }],
            followup=followup
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/v1/reindex")
async def reindex(background_tasks: BackgroundTasks, admin_token: str):
    verify_admin_token(admin_token)
    
    # Import crawler here to avoid circular imports
    from crawler import crawl_site
    
    background_tasks.add_task(crawl_site, SITE_ROOT)
    
    return {"message": "Reindexing started", "status": "in_progress"}

# Helper functions
def search_passages(query: str, top_k: int = 5) -> List[Dict[str, str]]:
    """Search for relevant passages using enhanced search engine"""
    try:
        # Use the new search engine
        results = search_pages(query, top_k)
        
        passages = []
        for result in results:
            passages.append({
                "url": result["url"],
                "title": result["title"],
                "excerpt": result["excerpt"],
                "headings": json.dumps(result["headings"]) if result["headings"] else ""
            })
        
        return passages
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        # Fallback to original FTS5 search
        with get_db() as conn:
            results = conn.execute("""
                SELECT p.url, p.title, p.body_text, p.headings,
                       bm25(pages_fts) as rank
                FROM pages_fts 
                JOIN pages p ON pages_fts.rowid = p.id
                WHERE pages_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (query, top_k)).fetchall()
            
            passages = []
            for row in results:
                body_text = row["body_text"] or ""
                excerpt = extract_excerpt(body_text, query)
                
                passages.append({
                    "url": row["url"],
                    "title": row["title"] or "SoftMania Page",
                    "excerpt": excerpt,
                    "headings": row["headings"] or ""
                })
            
            return passages

def extract_excerpt(text: str, query: str, max_length: int = 150) -> str:
    """Extract relevant excerpt from text based on query"""
    if not text:
        return ""
    
    # Simple excerpt extraction - find sentence containing query terms
    sentences = text.split('.')
    query_words = query.lower().split()
    
    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(word in sentence_lower for word in query_words):
            excerpt = sentence.strip()
            if len(excerpt) > max_length:
                excerpt = excerpt[:max_length] + "..."
            return excerpt
    
    # Fallback to first part of text
    return text[:max_length] + "..." if len(text) > max_length else text

def get_session_context(session_id: str) -> Optional[Dict]:
    """Get session context for conversation continuity"""
    try:
        with get_db() as conn:
            result = conn.execute(
                "SELECT context FROM sessions WHERE session_id = ?",
                (session_id,)
            ).fetchone()
            
            if result and result["context"]:
                return json.loads(result["context"])
    except Exception as e:
        logger.error(f"Error getting session context: {e}")
    
    return None

def update_session_context(session_id: str, query: str, response: str):
    """Update session context with latest interaction"""
    try:
        # Keep last 4 interactions for context
        context = get_session_context(session_id) or {"interactions": []}
        
        context["interactions"].append({
            "query": query,
            "response": response,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only last 4 interactions
        context["interactions"] = context["interactions"][-4:]
        
        with get_db() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO sessions (session_id, context, last_interaction)
                VALUES (?, ?, ?)
            """, (session_id, json.dumps(context), datetime.now().isoformat()))
            conn.commit()
            
    except Exception as e:
        logger.error(f"Error updating session context: {e}")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("SoftMania Assistant API started")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
