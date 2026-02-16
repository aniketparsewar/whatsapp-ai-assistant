"""
Intent Classifier
=================

Classifies user intent from natural language queries.

This helps the agent understand what the user wants:
- retrieve_messages: Get messages from a channel
- summarize: Summarize content
- draft_reply: Draft a response
- schedule_reminder: Set a reminder
- schedule_recurring: Set up recurring messages
- create_github_issue: Create GitHub issue
- create_notion_page: Create Notion page
- general_query: General question
"""

import re
from typing import Dict, List, Optional, Set

from src.utils.logger import get_logger


class IntentClassifier:
    """
    Classifies user intent from natural language.
    
    Uses pattern matching and keyword analysis to determine
    what the user wants to accomplish.
    
    Usage:
        classifier = IntentClassifier()
        intent = classifier.classify("Summarize messages from #general")
        # Returns: {"primary": "summarize", "confidence": 0.9, ...}
    """
    
    # Intent patterns with keywords and confidence weights
    INTENT_PATTERNS = {
        "retrieve_messages": {
            "keywords": [
                "get messages", "retrieve messages", "fetch messages",
                "show messages", "pull messages", "read messages",
                "what did they say", "what was said",
            ],
            "weight": 1.0,
        },
        "summarize": {
            "keywords": [
                "summarize", "summary", "give me a summary",
                "what happened", "catch me up", "brief me",
                "tl;dr", "recap", "overview",
            ],
            "weight": 1.0,
        },
        "draft_reply": {
            "keywords": [
                "draft", "write a reply", "compose", "response",
                "how should i reply", "what should i say",
                "help me respond", "suggest a reply",
            ],
            "weight": 1.0,
        },
        "schedule_reminder": {
            "keywords": [
                "remind me", "set a reminder", "schedule reminder",
                "reminder to", "remind me to", "in 5 minutes",
                "in 10 minutes", "in an hour", "tomorrow",
            ],
            "weight": 1.0,
        },
        "schedule_recurring": {
            "keywords": [
                "every day", "every morning", "every week",
                "schedule recurring", "daily message", "weekly message",
                "automate message", "post every",
            ],
            "weight": 1.0,
        },
        "create_github_issue": {
            "keywords": [
                "github issue", "create issue", "file an issue",
                "bug report", "track this", "github",
                "repository", "repo",
            ],
            "weight": 1.0,
        },
        "create_notion_page": {
            "keywords": [
                "notion", "create page", "notion page",
                "document this", "write to notion",
                "summarize in notion", "notion doc",
            ],
            "weight": 1.0,
        },
        "scan_issues": {
            "keywords": [
                "scan for issues", "find issues", "identify problems",
                "look for issues", "check for issues",
                "analyze issues", "any issues",
            ],
            "weight": 1.0,
        },
        "general_query": {
            "keywords": [],
            "weight": 0.5,  # Lower weight - fallback intent
        },
    }
    
    # Entity patterns
    CHANNEL_PATTERN = re.compile(r'#([\w-]+)')
    MENTION_PATTERN = re.compile(r'@(\w+)')
    TIME_PATTERN = re.compile(
        r'(\d+)\s*(minutes?|hours?|days?|weeks?)\s*(ago|from now)?',
        re.IGNORECASE
    )
    
    def __init__(self):
        """Initialize intent classifier."""
        self.logger = get_logger(__name__, component="intent_classifier")
    
    def classify(self, query: str) -> Dict:
        """
        Classify user intent from query.
        
        Args:
            query: User's natural language query
            
        Returns:
            Classification result with intent, confidence, and entities
        """
        query_lower = query.lower()
        
        # Score each intent
        scores = {}
        for intent, config in self.INTENT_PATTERNS.items():
            score = self._calculate_score(query_lower, config)
            scores[intent] = score
        
        # Get primary intent (highest score)
        primary_intent = max(scores, key=scores.get)
        confidence = scores[primary_intent]
        
        # Get secondary intents (above threshold)
        secondary_intents = [
            intent for intent, score in scores.items()
            if score > 0.3 and intent != primary_intent
        ]
        
        # Extract entities
        entities = self._extract_entities(query)
        
        result = {
            "primary": primary_intent,
            "confidence": round(confidence, 2),
            "secondary": secondary_intents,
            "entities": entities,
            "all_scores": {k: round(v, 2) for k, v in scores.items()},
        }
        
        self.logger.debug(
            "Intent classified",
            query=query[:50],
            primary=primary_intent,
            confidence=confidence,
        )
        
        return result
    
    def _calculate_score(self, query: str, config: Dict) -> float:
        """Calculate match score for an intent."""
        score = 0.0
        
        for keyword in config["keywords"]:
            if keyword in query:
                # Longer matches get higher scores
                score += len(keyword) * config["weight"]
        
        return score
    
    def _extract_entities(self, query: str) -> Dict:
        """Extract entities from query."""
        entities = {
            "channels": self.CHANNEL_PATTERN.findall(query),
            "mentions": self.MENTION_PATTERN.findall(query),
            "time_references": [],
        }
        
        # Extract time references
        for match in self.TIME_PATTERN.finditer(query):
            entities["time_references"].append({
                "amount": int(match.group(1)),
                "unit": match.group(2),
                "direction": match.group(3) or "from now",
            })
        
        # Extract time keywords
        time_keywords = [
            ("past 24 hours", {"hours": 24}),
            ("past day", {"hours": 24}),
            ("yesterday", {"hours": 24}),
            ("past week", {"days": 7}),
            ("this week", {"days": 7}),
            ("past month", {"days": 30}),
            ("this morning", {"hours": 12}),
        ]
        
        for keyword, time_ref in time_keywords:
            if keyword in query.lower():
                entities["time_references"].append({
                    "keyword": keyword,
                    **time_ref,
                })
        
        return entities
    
    def requires_rag(self, intent: str) -> bool:
        """
        Check if an intent requires RAG context.
        
        Args:
            intent: Classified intent
            
        Returns:
            True if RAG is needed
        """
        rag_intents = {
            "retrieve_messages",
            "summarize",
            "draft_reply",
            "scan_issues",
            "create_notion_page",
        }
        return intent in rag_intents
    
    def requires_tools(self, intent: str) -> List[str]:
        """
        Get list of tools needed for an intent.
        
        Args:
            intent: Classified intent
            
        Returns:
            List of required tool names
        """
        tool_mapping = {
            "retrieve_messages": ["whatsapp"],
            "summarize": ["whatsapp"],
            "draft_reply": ["whatsapp"],
            "schedule_reminder": ["scheduler", "whatsapp"],
            "schedule_recurring": ["scheduler", "whatsapp"],
            "create_github_issue": ["github", "whatsapp"],
            "create_notion_page": ["notion", "whatsapp"],
            "scan_issues": ["whatsapp"],
            "general_query": [],
        }
        return tool_mapping.get(intent, [])
