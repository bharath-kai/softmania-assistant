import sqlite3
import re
import json
from typing import List, Dict, Optional, Tuple
import logging
from dataclasses import dataclass
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    url: str
    title: str
    excerpt: str
    headings: List[str]
    score: float
    page_id: int

class SearchEngine:
    def __init__(self, database_path: str):
        self.database_path = database_path
        
    def search(self, query: str, top_k: int = 5, min_score: float = 0.1) -> List[SearchResult]:
        """Main search function using FTS5 and custom ranking"""
        if not query.strip():
            return []
        
        try:
            # Get FTS5 results
            fts_results = self._fts_search(query, top_k * 2)  # Get more for reranking
            
            # Rerank and filter results
            ranked_results = self._rerank_results(query, fts_results)
            
            # Filter by minimum score and limit
            filtered_results = [r for r in ranked_results if r.score >= min_score][:top_k]
            
            logger.info(f"Search for '{query}' returned {len(filtered_results)} results")
            return filtered_results
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    def _fts_search(self, query: str, limit: int) -> List[Dict]:
        """Perform FTS5 search"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        
        try:
            # Prepare FTS5 query
            fts_query = self._prepare_fts_query(query)
            
            results = conn.execute("""
                SELECT p.id, p.url, p.title, p.body_text, p.headings,
                       bm25(pages_fts) as fts_score,
                       snippet(pages_fts, 2, '<mark>', '</mark>', '...', 32) as snippet
                FROM pages_fts 
                JOIN pages p ON pages_fts.rowid = p.id
                WHERE pages_fts MATCH ?
                ORDER BY bm25(pages_fts)
                LIMIT ?
            """, (fts_query, limit)).fetchall()
            
            return [dict(row) for row in results]
            
        finally:
            conn.close()
    
    def _prepare_fts_query(self, query: str) -> str:
        """Prepare query for FTS5"""
        # Clean and tokenize query
        words = re.findall(r'\b\w+\b', query.lower())
        
        if not words:
            return query
        
        # Build FTS5 query with OR and phrase matching
        fts_parts = []
        
        # Add individual words
        for word in words:
            if len(word) > 2:  # Skip very short words
                fts_parts.append(f'"{word}"')
        
        # Add phrase if multiple words
        if len(words) > 1:
            phrase = ' '.join(words)
            fts_parts.append(f'"{phrase}"')
        
        return ' OR '.join(fts_parts) if fts_parts else query
    
    def _rerank_results(self, query: str, results: List[Dict]) -> List[SearchResult]:
        """Rerank results using custom scoring"""
        query_words = set(re.findall(r'\b\w+\b', query.lower()))
        ranked_results = []
        
        for result in results:
            # Calculate custom score
            score = self._calculate_score(query_words, result)
            
            # Extract excerpt
            excerpt = self._extract_excerpt(result['body_text'], query_words)
            
            # Parse headings
            headings = []
            try:
                headings = json.loads(result['headings'] or '[]')
            except:
                pass
            
            search_result = SearchResult(
                url=result['url'],
                title=result['title'] or 'SoftMania Page',
                excerpt=excerpt,
                headings=headings,
                score=score,
                page_id=result['id']
            )
            
            ranked_results.append(search_result)
        
        # Sort by score (higher is better)
        return sorted(ranked_results, key=lambda x: x.score, reverse=True)
    
    def _calculate_score(self, query_words: set, result: Dict) -> float:
        """Calculate custom relevance score"""
        score = 0.0
        
        # Base FTS5 score (negative, so we negate it)
        fts_score = -(result.get('fts_score', 0))
        score += fts_score * 0.3
        
        # Title matching (high weight)
        title = (result.get('title') or '').lower()
        title_words = set(re.findall(r'\b\w+\b', title))
        title_overlap = len(query_words & title_words)
        if title_overlap > 0:
            score += title_overlap * 2.0
        
        # Heading matching (medium weight)
        try:
            headings = json.loads(result.get('headings') or '[]')
            heading_text = ' '.join(headings).lower()
            heading_words = set(re.findall(r'\b\w+\b', heading_text))
            heading_overlap = len(query_words & heading_words)
            score += heading_overlap * 1.5
        except:
            pass
        
        # Body text matching (lower weight but important for context)
        body_text = (result.get('body_text') or '').lower()
        body_words = set(re.findall(r'\b\w+\b', body_text))
        body_overlap = len(query_words & body_words)
        score += body_overlap * 0.5
        
        # Boost for exact phrase matches
        query_phrase = ' '.join(query_words)
        if query_phrase in title:
            score += 3.0
        elif query_phrase in body_text:
            score += 1.0
        
        # URL quality boost (shorter, cleaner URLs often more relevant)
        url = result.get('url', '')
        if '/course' in url or '/training' in url:
            score += 0.5
        
        return max(0.0, score)
    
    def _extract_excerpt(self, text: str, query_words: set, max_length: int = 200) -> str:
        """Extract relevant excerpt from text"""
        if not text:
            return ""
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', text)
        
        # Score sentences by query word overlap
        best_sentence = ""
        best_score = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Skip very short sentences
                continue
                
            sentence_words = set(re.findall(r'\b\w+\b', sentence.lower()))
            overlap = len(query_words & sentence_words)
            
            if overlap > best_score:
                best_score = overlap
                best_sentence = sentence
        
        # If no good sentence found, use beginning of text
        if not best_sentence:
            best_sentence = text[:max_length]
        
        # Truncate if too long
        if len(best_sentence) > max_length:
            best_sentence = best_sentence[:max_length] + "..."
        
        return best_sentence.strip()
    
    def get_similar_pages(self, page_id: int, limit: int = 5) -> List[SearchResult]:
        """Find pages similar to a given page"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        
        try:
            # Get the source page
            source_page = conn.execute(
                "SELECT title, headings, body_text FROM pages WHERE id = ?", 
                (page_id,)
            ).fetchone()
            
            if not source_page:
                return []
            
            # Extract key terms from source page
            key_terms = self._extract_key_terms(source_page)
            
            if not key_terms:
                return []
            
            # Search for similar pages
            query = ' '.join(key_terms[:5])  # Use top 5 terms
            results = self.search(query, limit + 1)  # +1 to exclude source
            
            # Remove the source page from results
            return [r for r in results if r.page_id != page_id][:limit]
            
        finally:
            conn.close()
    
    def _extract_key_terms(self, page: Dict) -> List[str]:
        """Extract key terms from a page for similarity search"""
        text = f"{page['title']} {page['headings']} {page['body_text']}"
        words = re.findall(r'\b\w{3,}\b', text.lower())  # Words 3+ chars
        
        # Simple frequency-based term extraction
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Filter out common words
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'she', 'use', 'way', 'will', 'with'}
        
        filtered_freq = {word: freq for word, freq in word_freq.items() 
                        if word not in stop_words and freq > 1}
        
        # Return top terms by frequency
        return sorted(filtered_freq.keys(), key=lambda x: filtered_freq[x], reverse=True)

# Convenience functions for use in API
def search_pages(query: str, top_k: int = 5, database_path: str = None) -> List[Dict]:
    """Search pages and return as dictionaries"""
    if not database_path:
        database_path = Config.DATABASE_PATH
    
    engine = SearchEngine(database_path)
    results = engine.search(query, top_k)
    
    return [
        {
            "url": r.url,
            "title": r.title,
            "excerpt": r.excerpt,
            "headings": r.headings,
            "score": r.score
        }
        for r in results
    ]

def get_page_suggestions(page_id: int, limit: int = 3) -> List[Dict]:
    """Get similar page suggestions"""
    engine = SearchEngine(Config.DATABASE_PATH)
    results = engine.get_similar_pages(page_id, limit)
    
    return [
        {
            "url": r.url,
            "title": r.title,
            "excerpt": r.excerpt[:100] + "..." if len(r.excerpt) > 100 else r.excerpt
        }
        for r in results
    ]

# CLI interface for testing
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test SoftMania Search")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--database", default=Config.DATABASE_PATH, help="Database path")
    parser.add_argument("--limit", type=int, default=5, help="Number of results")
    
    args = parser.parse_args()
    
    logging.basicConfig(level=logging.INFO)
    
    results = search_pages(args.query, args.limit, args.database)
    
    print(f"\nSearch results for: '{args.query}'\n")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['title']}")
        print(f"   URL: {result['url']}")
        print(f"   Score: {result['score']:.2f}")
        print(f"   Excerpt: {result['excerpt']}")
        print()
