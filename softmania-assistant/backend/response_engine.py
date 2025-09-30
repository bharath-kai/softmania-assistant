import random
import re
import json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@dataclass
class ResponseContext:
    query: str
    query_type: str
    passages: List[Dict]
    confidence: str
    session_context: Optional[Dict] = None

class ResponseTemplateEngine:
    def __init__(self):
        self.templates = self._load_templates()
        self.query_classifiers = self._setup_query_classifiers()
        self.followup_generators = self._setup_followup_generators()
    
    def generate_response(self, query: str, passages: List[Dict], session_context: Optional[Dict] = None) -> Tuple[str, str]:
        """Generate a natural response with followup suggestions"""
        
        # Classify the query type
        query_type = self._classify_query(query)
        
        # Determine confidence level
        confidence = self._calculate_confidence(passages)
        
        # Create response context
        context = ResponseContext(
            query=query,
            query_type=query_type,
            passages=passages,
            confidence=confidence,
            session_context=session_context
        )
        
        # Generate main response
        response = self._generate_main_response(context)
        
        # Generate followup
        followup = self._generate_followup(context)
        
        return response, followup
    
    def _load_templates(self) -> Dict[str, List[str]]:
        """Load response templates organized by category"""
        return {
            "course_inquiry": [
                "Hey! I found some great course info on {title}: {excerpt} — check out {url} for all the details!",
                "Perfect question! According to {title}, {excerpt}. You can see the full course lineup at {url}.",
                "Great timing! The site shows: {excerpt} — from {title}. Visit {url} to learn more!",
                "Nice! I found this on the courses page: {excerpt}. Head over to {url} for complete information.",
                "Awesome question! Here's what {title} says: {excerpt}. Check {url} for schedules and pricing!"
            ],
            
            "enrollment": [
                "Hey! Here's how to get started: {excerpt} — from {title}. Visit {url} to begin your enrollment!",
                "Perfect! The enrollment process is explained on {title}: {excerpt}. Go to {url} to sign up!",
                "Great question! According to {title}, {excerpt}. You can start at {url}.",
                "Nice! Here's the enrollment info from {title}: {excerpt}. Check out {url} to get started!"
            ],
            
            "labs_hands_on": [
                "Awesome! I found lab information on {title}: {excerpt} — see {url} for hands-on details!",
                "Perfect! The labs section shows: {excerpt} — from {title}. Visit {url} for more lab info!",
                "Great question about labs! According to {title}, {excerpt}. Check {url} for lab schedules!",
                "Nice! Here's what I found about hands-on training: {excerpt} — from {title} at {url}."
            ],
            
            "contact_support": [
                "Hey! Here's the contact info from {title}: {excerpt} — visit {url} for more ways to reach them!",
                "Perfect! I found the contact details: {excerpt} — from {title}. Check {url} for complete info!",
                "Great! Here's how to get in touch: {excerpt} — according to {title} at {url}.",
                "Nice! The contact information shows: {excerpt} — from {title}. Visit {url} for more details!"
            ],
            
            "pricing_cost": [
                "Hey! I found pricing info on {title}: {excerpt} — check {url} for complete pricing details!",
                "Perfect timing! The pricing page shows: {excerpt} — from {title}. Visit {url} for current rates!",
                "Great question! According to {title}, {excerpt}. See {url} for detailed pricing!",
                "Nice! Here's the cost information: {excerpt} — from {title} at {url}."
            ],
            
            "schedule_timing": [
                "Hey! I found schedule info on {title}: {excerpt} — visit {url} for complete schedules!",
                "Perfect! The scheduling details show: {excerpt} — from {title}. Check {url} for dates!",
                "Great question! According to {title}, {excerpt}. See {url} for current schedules!",
                "Nice! Here's the timing information: {excerpt} — from {title} at {url}."
            ],
            
            "general": [
                "Hey! I found this on {title}: {excerpt} — see {url} for more details!",
                "Here's what I found: {excerpt} — from {title}. Check out {url}!",
                "Good question! According to {title}, {excerpt}. Visit {url} for more info!",
                "Nice! The site says: {excerpt} — from {title} at {url}.",
                "Perfect! I found this information: {excerpt} — on {title}. See {url} for details!"
            ],
            
            "multiple_results": [
                "Hey! I found several relevant pages. Here's a summary:",
                "Great question! I found multiple resources for you:",
                "Perfect! There are several pages that cover this topic:",
                "Nice! I found a few different resources that might help:",
                "Awesome! Here are the main resources I found:"
            ],
            
            "no_results": [
                "I'm sorry — I couldn't find that specific information on the SoftMania site. Would you like me to search for courses, labs, or contact info instead?",
                "Hmm, I don't have information about that from the SoftMania site. Want me to help you find course details or contact information?",
                "That's not something I found on the site. How about searching for Splunk training or lab information?",
                "I couldn't locate that on the SoftMania site. Would you like me to look for course schedules or enrollment info?",
                "Sorry, I don't see that information on the site. Can I help you find training programs or contact details instead?"
            ]
        }
    
    def _setup_query_classifiers(self) -> Dict[str, List[str]]:
        """Setup query classification patterns"""
        return {
            "course_inquiry": [
                r"\b(course|courses|training|program|programs|curriculum|class|classes)\b",
                r"\b(what.*offer|available.*course|course.*available)\b",
                r"\b(splunk.*course|course.*splunk)\b"
            ],
            
            "enrollment": [
                r"\b(enroll|enrollment|register|registration|sign up|signup|join)\b",
                r"\b(how.*enroll|how.*register|how.*sign up)\b",
                r"\b(apply|application)\b"
            ],
            
            "labs_hands_on": [
                r"\b(lab|labs|hands.on|practical|practice|exercise)\b",
                r"\b(hands.on.*training|practical.*training)\b",
                r"\b(lab.*session|lab.*work)\b"
            ],
            
            "contact_support": [
                r"\b(contact|phone|email|address|location|office)\b",
                r"\b(how.*contact|get.*touch|reach.*you)\b",
                r"\b(support|help|assistance)\b"
            ],
            
            "pricing_cost": [
                r"\b(price|pricing|cost|fee|fees|rate|rates|charge)\b",
                r"\b(how much|what.*cost|price.*course)\b",
                r"\b(expensive|cheap|affordable)\b"
            ],
            
            "schedule_timing": [
                r"\b(schedule|timing|time|date|dates|when)\b",
                r"\b(start.*date|course.*schedule|class.*time)\b",
                r"\b(available.*time|time.*available)\b"
            ]
        }
    
    def _setup_followup_generators(self) -> Dict[str, List[str]]:
        """Setup followup suggestion patterns"""
        return {
            "course_inquiry": [
                "Want to know about course schedules or pricing?",
                "Interested in enrollment details or lab information?",
                "Need info about prerequisites or certification?",
                "Want to see course schedules or contact information?"
            ],
            
            "enrollment": [
                "Need course schedules or pricing information?",
                "Want to know about prerequisites or lab details?",
                "Interested in contact information or course content?",
                "Need help with course selection or timing?"
            ],
            
            "labs_hands_on": [
                "Want to know about lab schedules or enrollment?",
                "Interested in course content or pricing?",
                "Need contact information or prerequisites?",
                "Want to see available lab times or booking info?"
            ],
            
            "contact_support": [
                "Need course information or schedules?",
                "Want to know about enrollment or pricing?",
                "Interested in lab details or training programs?",
                "Need help with course selection or timing?"
            ],
            
            "pricing_cost": [
                "Want to see course schedules or content details?",
                "Interested in enrollment process or lab information?",
                "Need contact information or prerequisites?",
                "Want to know about certification or course duration?"
            ],
            
            "schedule_timing": [
                "Want to know about pricing or enrollment?",
                "Interested in course content or lab details?",
                "Need contact information or prerequisites?",
                "Want to see available courses or certification info?"
            ],
            
            "general": [
                "Want to know more about courses, labs, or contact information?",
                "Interested in enrollment, pricing, or schedules?",
                "Need help with course selection or training details?",
                "Want to explore training programs or certification options?"
            ]
        }
    
    def _classify_query(self, query: str) -> str:
        """Classify the query type based on keywords and patterns"""
        query_lower = query.lower()
        
        # Score each category
        category_scores = {}
        
        for category, patterns in self.query_classifiers.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, query_lower))
                score += matches
            category_scores[category] = score
        
        # Return the highest scoring category, or 'general' if no clear winner
        if max(category_scores.values()) > 0:
            return max(category_scores, key=category_scores.get)
        
        return "general"
    
    def _calculate_confidence(self, passages: List[Dict]) -> str:
        """Calculate confidence level based on search results"""
        if not passages:
            return "Low"
        
        if len(passages) >= 3:
            return "High"
        elif len(passages) >= 2:
            return "Medium"
        else:
            return "Medium"
    
    def _generate_main_response(self, context: ResponseContext) -> str:
        """Generate the main response text"""
        if not context.passages:
            # No results found
            template = random.choice(self.templates["no_results"])
            return template
        
        if len(context.passages) == 1:
            # Single result
            return self._generate_single_result_response(context)
        else:
            # Multiple results
            return self._generate_multiple_results_response(context)
    
    def _generate_single_result_response(self, context: ResponseContext) -> str:
        """Generate response for single search result"""
        passage = context.passages[0]
        
        # Choose template based on query type
        template_category = context.query_type
        if template_category not in self.templates:
            template_category = "general"
        
        template = random.choice(self.templates[template_category])
        
        # Format the template
        response = template.format(
            title=passage.get("title", "SoftMania Page"),
            excerpt=self._clean_excerpt(passage.get("excerpt", "")),
            url=passage.get("url", "")
        )
        
        # Add source citation
        response += f"\n\nSource: {passage.get('title', 'SoftMania Page')} — {passage.get('url', '')}"
        
        return response
    
    def _generate_multiple_results_response(self, context: ResponseContext) -> str:
        """Generate response for multiple search results"""
        intro_template = random.choice(self.templates["multiple_results"])
        response = intro_template + "\n\n"
        
        # Add bullet points for each result
        for i, passage in enumerate(context.passages[:3], 1):
            title = passage.get("title", "SoftMania Page")
            excerpt = self._clean_excerpt(passage.get("excerpt", ""))[:100] + "..."
            url = passage.get("url", "")
            
            response += f"• **{title}**: {excerpt} — [View details]({url})\n"
        
        # Add sources section
        response += "\n**Sources:**\n"
        for passage in context.passages[:3]:
            response += f"• {passage.get('title', 'SoftMania Page')} — {passage.get('url', '')}\n"
        
        return response
    
    def _generate_followup(self, context: ResponseContext) -> str:
        """Generate followup suggestions"""
        followup_category = context.query_type
        if followup_category not in self.followup_generators:
            followup_category = "general"
        
        return random.choice(self.followup_generators[followup_category])
    
    def _clean_excerpt(self, excerpt: str) -> str:
        """Clean and format excerpt text"""
        if not excerpt:
            return "Information available on the page"
        
        # Remove extra whitespace
        excerpt = re.sub(r'\s+', ' ', excerpt.strip())
        
        # Ensure it ends with proper punctuation
        if excerpt and not excerpt[-1] in '.!?':
            excerpt += "."
        
        return excerpt
    
    def generate_conversation_starters(self) -> List[str]:
        """Generate conversation starter suggestions"""
        return [
            "What Splunk courses do you offer?",
            "How do I enroll in training?",
            "Do you provide hands-on labs?",
            "What are your contact details?",
            "What's the cost of your training programs?",
            "When do courses start?",
            "What prerequisites do I need?",
            "Do you offer certification programs?"
        ]
    
    def generate_quick_replies(self, query_type: str) -> List[str]:
        """Generate quick reply suggestions based on query type"""
        quick_replies = {
            "course_inquiry": [
                "Show me course schedules",
                "What's the pricing?",
                "How do I enroll?"
            ],
            "enrollment": [
                "What are the prerequisites?",
                "Show me course dates",
                "What's included in the course?"
            ],
            "labs_hands_on": [
                "When are lab sessions?",
                "How do I book a lab?",
                "What equipment is provided?"
            ],
            "contact_support": [
                "Show me office hours",
                "What's the phone number?",
                "Where are you located?"
            ],
            "pricing_cost": [
                "Are there discounts available?",
                "What payment methods do you accept?",
                "Is there a refund policy?"
            ],
            "schedule_timing": [
                "Show me upcoming dates",
                "Are there evening classes?",
                "What's the course duration?"
            ]
        }
        
        return quick_replies.get(query_type, [
            "Tell me about courses",
            "Show me contact info",
            "What about pricing?"
        ])

# Convenience function for use in API
def generate_response_with_templates(query: str, passages: List[Dict], session_context: Optional[Dict] = None) -> Tuple[str, str]:
    """Generate response using the template engine"""
    engine = ResponseTemplateEngine()
    return engine.generate_response(query, passages, session_context)

# CLI interface for testing
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Response Template Engine")
    parser.add_argument("query", help="Test query")
    parser.add_argument("--passages", help="JSON file with test passages")
    
    args = parser.parse_args()
    
    # Load test passages if provided
    passages = []
    if args.passages:
        with open(args.passages, 'r') as f:
            passages = json.load(f)
    else:
        # Default test passage
        passages = [{
            "title": "Splunk Administration Course",
            "excerpt": "Learn Splunk administration fundamentals including installation, configuration, and user management.",
            "url": "https://splunk.softmania.in/courses/admin"
        }]
    
    engine = ResponseTemplateEngine()
    response, followup = engine.generate_response(args.query, passages)
    
    print(f"Query: {args.query}")
    print(f"Query Type: {engine._classify_query(args.query)}")
    print(f"\nResponse:\n{response}")
    print(f"\nFollowup: {followup}")
    
    # Show quick replies
    query_type = engine._classify_query(args.query)
    quick_replies = engine.generate_quick_replies(query_type)
    print(f"\nQuick Replies: {quick_replies}")
