"""
Tests for Agent
===============
"""

import pytest
from src.agent.intent_classifier import IntentClassifier
from src.agent.prompt_builder import PromptBuilder
from src.utils.config import AgentConfig


class TestIntentClassifier:
    """Tests for intent classification."""
    
    def test_classify_summarize(self):
        classifier = IntentClassifier()
        
        result = classifier.classify("Summarize messages from #general")
        
        assert result["primary"] in ["summarize", "retrieve_messages"]
        assert result["confidence"] > 0
    
    def test_classify_reminder(self):
        classifier = IntentClassifier()
        
        result = classifier.classify("Remind me to send email in 5 minutes")
        
        assert result["primary"] == "schedule_reminder"
    
    def test_extract_entities(self):
        classifier = IntentClassifier()
        
        result = classifier.classify("Get messages from #project-alpha")
        
        assert "project-alpha" in result["entities"]["channels"]
    
    def test_requires_rag(self):
        classifier = IntentClassifier()
        
        assert classifier.requires_rag("summarize") is True
        assert classifier.requires_rag("general_query") is False


class TestPromptBuilder:
    """Tests for prompt building."""
    
    def test_build_basic_prompt(self):
        config = AgentConfig()
        builder = PromptBuilder(config)
        
        prompt = builder.build(
            user_message="Hello",
            conversation_history=[],
            memory_context={},
        )
        
        assert "Hello" in prompt
        assert "Your Persona" in prompt
    
    def test_build_with_history(self):
        config = AgentConfig()
        builder = PromptBuilder(config)
        
        history = [
            {"role": "user", "content": "Previous message"},
        ]
        
        prompt = builder.build(
            user_message="Current message",
            conversation_history=history,
            memory_context={},
        )
        
        assert "Previous message" in prompt
        assert "Current message" in prompt
