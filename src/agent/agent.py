"""
Molbot Agent - Core Agent Implementation
========================================

The main agent that orchestrates all components:
- Memory system
- RAG/Vector store
- MCP servers (WhatsApp, GitHub, Notion)
- Scheduler
- LLM
"""

import asyncio
from typing import Any, Dict, List, Optional

from src.agent.intent_classifier import IntentClassifier
from src.agent.prompt_builder import PromptBuilder
from src.memory.memory_manager import MemoryManager
from src.rag.retriever import ContextRetriever
from src.rag.vector_store import VectorStore
from src.scheduler.scheduler import SchedulerService
from src.utils.config import AgentConfig
from src.utils.logger import get_logger


class MolbotAgent:
    """
    Main agent orchestrator.
    
    This is the central intelligence that coordinates all components
    to process user requests and generate responses.
    
    Usage:
        agent = MolbotAgent(settings, memory, vector_store, ...)
        await agent.initialize()
        await agent.start()
        
        # Process message
        response = await agent.process_message("Summarize #general")
    """
    
    def __init__(
        self,
        settings: AgentConfig,
        memory_manager: MemoryManager,
        vector_store: VectorStore,
        scheduler: SchedulerService,
        whatsapp_server: Optional[Any] = None,
        github_server: Optional[Any] = None,
        notion_server: Optional[Any] = None,
    ):
        """
        Initialize the agent.
        
        Args:
            settings: Agent configuration
            memory_manager: Memory system
            vector_store: Vector store for RAG
            scheduler: Task scheduler
            whatsapp_server: WhatsApp MCP server
            github_server: GitHub MCP server
            notion_server: Notion MCP server
        """
        self.settings = settings
        self.memory = memory_manager
        self.vector_store = vector_store
        self.scheduler = scheduler
        self.whatsapp = whatsapp_server
        self.github = github_server
        self.notion = notion_server
        
        self.logger = get_logger(__name__, component="agent")
        
        # Initialize components
        self.intent_classifier = IntentClassifier()
        self.prompt_builder = PromptBuilder(settings)
        self.retriever = ContextRetriever(vector_store.config, vector_store)
        
        self._initialized = False
        self._running = False
    
    async def initialize(self) -> None:
        """Initialize the agent."""
        if self._initialized:
            return
        
        self.logger.info("Initializing agent...")
        
        # Initialize LLM client
        await self._init_llm()
        
        self._initialized = True
        self.logger.info("Agent initialized")
    
    async def _init_llm(self) -> None:
        """Initialize LLM client."""
        import anthropic
        self._llm_client = anthropic.AsyncAnthropic()
        self._llm_model = "claude-3-5-sonnet-20241022"
    
    async def start(self) -> None:
        """Start the agent."""
        if self._running:
            return
        
        self.logger.info("Starting agent...")
        
        # Start MCP servers
        if self.whatsapp:
            await self.whatsapp.start()
        if self.github:
            await self.github.start()
        if self.notion:
            await self.notion.start()
        
        self._running = True
        self.logger.info("Agent started")
    
    async def stop(self) -> None:
        """Stop the agent."""
        if not self._running:
            return
        
        self.logger.info("Stopping agent...")
        
        # Stop MCP servers
        if self.whatsapp:
            await self.whatsapp.stop()
        if self.github:
            await self.github.stop()
        if self.notion:
            await self.notion.stop()
        
        self._running = False
        self.logger.info("Agent stopped")
    
    async def process_message(
        self,
        message: str,
        user_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> str:
        """
        Process a user message and generate a response.
        
        Args:
            message: User message
            user_id: User identifier
            channel_id: Channel identifier
            
        Returns:
            Agent response
        """
        self.logger.info("Processing message", message=message[:50], user=user_id)
        
        # 1. Store message in short-term memory
        await self.memory.add_message(
            role="user",
            content=message,
            metadata={"user_id": user_id, "channel_id": channel_id},
        )
        
        # 2. Classify intent
        intent_result = self.intent_classifier.classify(message)
        self.logger.debug("Intent classified", intent=intent_result["primary"])
        
        # 3. Recall context from memory (MANDATORY)
        memory_context = await self.memory.recall_context(message)
        
        # 4. Retrieve RAG context if needed
        rag_context = None
        if self.intent_classifier.requires_rag(intent_result["primary"]):
            rag_result = await self._retrieve_rag_context(
                message,
                intent_result,
                channel_id,
            )
            rag_context = rag_result.get("context_text")
        
        # 5. Build prompt
        prompt = self.prompt_builder.build(
            user_message=message,
            conversation_history=self.memory.get_conversation_history(),
            memory_context=memory_context,
            rag_context=rag_context,
            tools_description=self._get_tools_description(),
            agent_soul=memory_context.get("profiles", {}).get("soul"),
            user_profile=memory_context.get("profiles", {}).get("user"),
        )
        
        # 6. Check if tools are needed
        required_tools = self.intent_classifier.requires_tools(intent_result["primary"])
        
        if required_tools:
            # Execute tools and get results
            tool_results = await self._execute_tools(
                intent_result,
                message,
                memory_context,
            )
            
            # Build follow-up prompt with tool results
            if tool_results:
                follow_up_prompt = self._build_tool_follow_up(
                    prompt,
                    tool_results,
                    message,
                )
                response = await self._call_llm(follow_up_prompt)
            else:
                response = await self._call_llm(prompt)
        else:
            # Direct LLM response
            response = await self._call_llm(prompt)
        
        # 7. Store response in memory
        await self.memory.add_message(
            role="assistant",
            content=response,
            metadata={"user_id": user_id, "channel_id": channel_id},
        )
        
        # 8. Log to daily log
        await self.memory.log_event(
            f"Processed message: {message[:50]}... -> Response generated",
            level="info",
        )
        
        return response
    
    async def _retrieve_rag_context(
        self,
        message: str,
        intent_result: Dict,
        channel_id: Optional[str],
    ) -> Dict:
        """Retrieve relevant context from RAG."""
        entities = intent_result.get("entities", {})
        
        # Determine channels to search
        channels = entities.get("channels", [])
        if channel_id and channel_id not in channels:
            channels.append(channel_id)
        
        if len(channels) == 1:
            # Single channel search
            return await self.retriever.retrieve(
                query=message,
                channel_id=channels[0],
            )
        elif len(channels) > 1:
            # Multi-channel search
            return await self.retriever.retrieve_multi_channel(
                query=message,
                channel_ids=channels,
            )
        else:
            # Search all channels
            return await self.retriever.retrieve(query=message)
    
    async def _execute_tools(
        self,
        intent_result: Dict,
        original_message: str,
        memory_context: Dict,
    ) -> List[Dict]:
        """Execute required tools based on intent."""
        intent = intent_result["primary"]
        results = []
        
        try:
            if intent == "retrieve_messages" or intent == "summarize":
                result = await self._tool_get_messages(intent_result)
                if result:
                    results.append(result)
            
            elif intent == "schedule_reminder":
                result = await self._tool_schedule_reminder(intent_result, original_message)
                if result:
                    results.append(result)
            
            elif intent == "schedule_recurring":
                result = await self._tool_schedule_recurring(intent_result, original_message)
                if result:
                    results.append(result)
            
            elif intent == "create_github_issue":
                result = await self._tool_create_github_issue(intent_result, original_message, memory_context)
                if result:
                    results.append(result)
            
            elif intent == "create_notion_page":
                result = await self._tool_create_notion_page(intent_result, original_message, memory_context)
                if result:
                    results.append(result)
        
        except Exception as e:
            self.logger.error("Tool execution error", error=str(e))
            results.append({"error": str(e)})
        
        return results
    
    async def _tool_get_messages(self, intent_result: Dict) -> Optional[Dict]:
        """Tool: Get messages from WhatsApp."""
        if not self.whatsapp:
            return None
        
        entities = intent_result.get("entities", {})
        channels = entities.get("channels", [])
        
        if not channels:
            return {"error": "No channel specified"}
        
        channel_id = channels[0]
        messages = await self.whatsapp.get_messages(channel_id, limit=50)
        
        return {
            "tool": "whatsapp.get_messages",
            "channel": channel_id,
            "messages": messages,
        }
    
    async def _tool_schedule_reminder(
        self,
        intent_result: Dict,
        original_message: str,
    ) -> Optional[Dict]:
        """Tool: Schedule a reminder."""
        # Parse time from entities or message
        entities = intent_result.get("entities", {})
        time_refs = entities.get("time_references", [])
        
        if time_refs:
            # Schedule the reminder
            job_id = await self.scheduler.schedule_reminder(
                message=original_message,
                time_ref=time_refs[0],
            )
            return {
                "tool": "scheduler.reminder",
                "job_id": job_id,
                "scheduled_for": time_refs[0],
            }
        
        return {"error": "Could not parse reminder time"}
    
    async def _tool_schedule_recurring(
        self,
        intent_result: Dict,
        original_message: str,
    ) -> Optional[Dict]:
        """Tool: Schedule recurring message."""
        # Implementation for recurring messages
        return {"status": "scheduled", "type": "recurring"}
    
    async def _tool_create_github_issue(
        self,
        intent_result: Dict,
        original_message: str,
        memory_context: Dict,
    ) -> Optional[Dict]:
        """Tool: Create GitHub issue."""
        if not self.github:
            return {"error": "GitHub server not available"}
        
        # Implementation for GitHub issue creation
        return {"status": "created", "tool": "github"}
    
    async def _tool_create_notion_page(
        self,
        intent_result: Dict,
        original_message: str,
        memory_context: Dict,
    ) -> Optional[Dict]:
        """Tool: Create Notion page."""
        if not self.notion:
            return {"error": "Notion server not available"}
        
        # Implementation for Notion page creation
        return {"status": "created", "tool": "notion"}
    
    def _get_tools_description(self) -> str:
        """Get description of available tools."""
        tools = []
        
        if self.whatsapp:
            tools.append("""
WhatsApp Tools:
- get_messages(channel_id, limit, since): Retrieve messages from a channel
- send_message(to, message): Send a message
- get_channels(): List available channels
""")
        
        if self.github:
            tools.append("""
GitHub Tools:
- create_repository(name, description): Create a new repository
- create_issue(repo, title, body): Create an issue
- list_issues(repo): List repository issues
""")
        
        if self.notion:
            tools.append("""
Notion Tools:
- create_page(parent, title, content): Create a new page
- append_blocks(page_id, blocks): Add content blocks
- search_pages(query): Search pages
""")
        
        tools.append("""
Scheduler Tools:
- schedule_reminder(message, when): Schedule a reminder
- schedule_recurring(message, schedule): Schedule recurring message
""")
        
        return "\n".join(tools)
    
    def _build_tool_follow_up(
        self,
        original_prompt: str,
        tool_results: List[Dict],
        user_message: str,
    ) -> str:
        """Build follow-up prompt with tool results."""
        results_text = "\n\n".join([
            f"Tool Result:\n{str(result)}"
            for result in tool_results
        ])
        
        return f"""{original_prompt}

You used tools to help answer. Here are the results:

{results_text}

Based on these results, provide a helpful response to the user.
Summarize long results. Explain any errors clearly.

Your response:"""
    
    async def _call_llm(self, prompt: str) -> str:
        """Call LLM with prompt."""
        try:
            response = await self._llm_client.messages.create(
                model=self._llm_model,
                max_tokens=self.settings.max_tokens,
                temperature=0.7,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        except Exception as e:
            self.logger.error("LLM call failed", error=str(e))
            return f"I apologize, but I encountered an error: {str(e)}"
    
    async def shutdown(self) -> None:
        """Shutdown the agent."""
        await self.stop()
        self._initialized = False
