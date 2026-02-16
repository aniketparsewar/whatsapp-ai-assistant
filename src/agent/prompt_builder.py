"""
Prompt Builder
==============

Builds prompts for the LLM with proper context.

This module constructs prompts that include:
- System persona (from SOUL.md)
- User profile (from USER.md)
- Conversation history
- Retrieved context (RAG)
- Tool descriptions
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.utils.config import AgentConfig
from src.utils.logger import get_logger


class PromptBuilder:
    """
    Builds structured prompts for the LLM.
    
    Ensures all relevant context is included in the prompt
    while respecting token limits.
    
    Usage:
        builder = PromptBuilder(config)
        prompt = builder.build(
            user_message="Summarize #general",
            context={...},
            tools=[...],
        )
    """
    
    def __init__(self, config: AgentConfig):
        """
        Initialize prompt builder.
        
        Args:
            config: Agent configuration
        """
        self.config = config
        self.logger = get_logger(__name__, component="prompt_builder")
    
    def build(
        self,
        user_message: str,
        conversation_history: List[Dict],
        memory_context: Dict[str, Any],
        rag_context: Optional[str] = None,
        tools_description: Optional[str] = None,
        agent_soul: Optional[str] = None,
        user_profile: Optional[Dict] = None,
    ) -> str:
        """
        Build a complete prompt for the LLM.
        
        Args:
            user_message: Current user message
            conversation_history: Recent conversation
            memory_context: Retrieved memory context
            rag_context: Retrieved RAG context
            tools_description: Available tools description
            agent_soul: Agent persona (SOUL.md content)
            user_profile: User profile info
            
        Returns:
            Complete prompt string
        """
        parts = []
        
        # 1. System persona
        parts.append(self._build_system_section(agent_soul))
        
        # 2. User context
        if user_profile:
            parts.append(self._build_user_section(user_profile))
        
        # 3. Available tools
        if tools_description:
            parts.append(self._build_tools_section(tools_description))
        
        # 4. Memory context
        if memory_context:
            parts.append(self._build_memory_section(memory_context))
        
        # 5. RAG context
        if rag_context:
            parts.append(self._build_rag_section(rag_context))
        
        # 6. Conversation history
        if conversation_history:
            parts.append(self._build_history_section(conversation_history))
        
        # 7. Current query
        parts.append(self._build_query_section(user_message))
        
        return "\n\n".join(parts)
    
    def _build_system_section(self, agent_soul: Optional[str]) -> str:
        """Build system/persona section."""
        if agent_soul:
            return f"""# Your Persona

{agent_soul}
"""
        return """# Your Persona

You are Molbot, a helpful WhatsApp AI assistant.
You help users with message management, scheduling, and integrations.
Always be professional, concise, and helpful.
"""
    
    def _build_user_section(self, user_profile: Dict) -> str:
        """Build user profile section."""
        profile_lines = []
        for key, value in user_profile.items():
            if value:
                profile_lines.append(f"- {key.replace('_', ' ').title()}: {value}")
        
        if profile_lines:
            return f"""# User Profile

{chr(10).join(profile_lines)}
"""
        return ""
    
    def _build_tools_section(self, tools_description: str) -> str:
        """Build tools section."""
        return f"""# Available Tools

You have access to the following tools:

{tools_description}

Use these tools when needed to fulfill the user's request.
"""
    
    def _build_memory_section(self, memory_context: Dict) -> str:
        """Build memory context section."""
        sections = ["# Memory Context"]
        
        # Add working notes if present
        if memory_context.get("working_notes"):
            sections.append("\n## Working Notes")
            for note in memory_context["working_notes"][:5]:
                sections.append(f"- [{note['category']}] {note['content']}")
        
        # Add long-term memory if present
        if memory_context.get("long_term_memory"):
            sections.append("\n## Relevant Past Knowledge")
            for item in memory_context["long_term_memory"][:3]:
                sections.append(f"- {item['title']}: {item['content'][:200]}")
        
        return "\n".join(sections)
    
    def _build_rag_section(self, rag_context: str) -> str:
        """Build RAG context section."""
        return f"""# Retrieved Context

The following relevant messages were found:

{rag_context}

Use this context to answer the user's question accurately.
Cite sources when providing information.
"""
    
    def _build_history_section(self, history: List[Dict]) -> str:
        """Build conversation history section."""
        lines = ["# Conversation History"]
        
        for msg in history[-self.config.max_context_messages:]:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            
            if role == "user":
                lines.append(f"User: {content}")
            elif role == "assistant":
                lines.append(f"Assistant: {content}")
            elif role == "tool":
                lines.append(f"Tool ({msg.get('metadata', {}).get('tool', 'unknown')}): {content[:100]}")
        
        return "\n\n".join(lines)
    
    def _build_query_section(self, user_message: str) -> str:
        """Build current query section."""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        return f"""# Current Request

Current time: {current_time}

User: {user_message}

Assistant:"""
    
    def build_tool_result_prompt(
        self,
        tool_name: str,
        tool_result: Any,
        original_query: str,
    ) -> str:
        """
        Build prompt for processing tool results.
        
        Args:
            tool_name: Name of tool that was called
            tool_result: Result from tool
            original_query: Original user query
            
        Returns:
            Prompt for processing result
        """
        result_str = str(tool_result)
        if len(result_str) > 2000:
            result_str = result_str[:2000] + "... [truncated]"
        
        return f"""You called the tool '{tool_name}' and received this result:

{result_str}

Based on this result, please respond to the user's original request:
"{original_query}"

Provide a helpful, natural response. Summarize if the result is long.
If there are errors, explain them clearly.

Your response:"""
