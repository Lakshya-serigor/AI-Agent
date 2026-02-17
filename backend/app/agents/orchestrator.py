"""
Agent Orchestrator - Coordinates agent execution and manages agent runs.
"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional, AsyncIterator, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.models.agent_run import AgentRun, AgentRunStatus
from app.models.message import Message
from app.models.thread import Thread
from app.services.message_service import MessageService
from app.agents.base import (
    BaseAgent,
    AgentRegistry,
    AgentType,
    ThreadContext,
    AgentRequest,
    AgentResponse,
    StreamChunk,
)
from app.agents.llm_client import get_llm_client, LLMClient
from app.websocket.connection_manager import get_connection_manager

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Orchestrates agent execution within threads.
    
    Responsibilities:
    - Gather context from thread history
    - Create and track agent runs
    - Invoke appropriate agents
    - Stream responses back to thread
    - Handle errors and retries
    - Broadcast events via WebSocket
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.message_service = MessageService(session)
        self.llm_client = get_llm_client()
        self.ws_manager = get_connection_manager()
    
    async def gather_context(
        self,
        thread_id: uuid.UUID,
        message_limit: int = 50,
        include_artifacts: bool = True,
    ) -> ThreadContext:
        """
        Gather relevant context from a thread for agent consumption.
        
        Args:
            thread_id: The thread to gather context from
            message_limit: Maximum messages to include
            include_artifacts: Whether to include artifact content
            
        Returns:
            ThreadContext with all relevant information
        """
        # Get thread info
        thread = await self.session.get(Thread, thread_id)
        if not thread:
            raise ValueError(f"Thread {thread_id} not found")
        
        # Get recent messages
        messages_result = await self.session.execute(
            select(Message)
            .where(Message.thread_id == thread_id)
            .order_by(Message.created_at.desc())
            .limit(message_limit)
        )
        messages = list(reversed(messages_result.scalars().all()))
        
        # Build conversation history
        conversation: List[Dict[str, Any]] = []
        artifacts: Dict[str, Any] = {}
        
        for msg in messages:
            msg_data = {
                "id": str(msg.id),
                "role": msg.sender_type,  # 'user' or 'agent'
                "content": msg.content,
                "sender_id": str(msg.sender_id) if msg.sender_id else msg.agent_type,
                "created_at": msg.created_at.isoformat(),
            }
            
            if msg.metadata:
                msg_data["metadata"] = msg.metadata
            
            conversation.append(msg_data)
            
            # Extract artifacts from messages
            if include_artifacts and msg.metadata:
                if "artifacts" in msg.metadata:
                    for artifact in msg.metadata["artifacts"]:
                        artifacts[artifact.get("name", f"artifact_{len(artifacts)}")] = artifact
        
        return ThreadContext(
            thread_id=thread_id,
            thread_name=thread.name,
            thread_metadata=thread.metadata or {},
            conversation_history=conversation,
            artifacts=artifacts,
            participants=self._get_thread_participants(messages),
        )
    
    def _get_thread_participants(self, messages: List[Message]) -> List[str]:
        """Extract unique participants from messages."""
        participants = set()
        for msg in messages:
            if msg.sender_id:
                participants.add(str(msg.sender_id))
            elif msg.agent_type:
                participants.add(f"agent:{msg.agent_type}")
        return list(participants)
    
    async def create_agent_run(
        self,
        thread_id: uuid.UUID,
        agent_type: AgentType,
        request: AgentRequest,
        triggered_by: str,
    ) -> AgentRun:
        """
        Create a new agent run record.
        
        Args:
            thread_id: Thread the agent is running in
            agent_type: Type of agent being run
            request: The agent request
            triggered_by: User email or system that triggered the run
            
        Returns:
            The created AgentRun record
        """
        run = AgentRun(
            thread_id=thread_id,
            agent_type=agent_type.value,
            status=AgentRunStatus.PENDING.value,
            triggered_by=triggered_by,
            input_message=request.query,
            metadata={
                "context_size": len(request.context.conversation_history) if request.context else 0,
                "tools_available": [t.name for t in request.tools] if request.tools else [],
            }
        )
        
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        
        logger.info(f"Created agent run {run.id} for {agent_type.value} in thread {thread_id}")
        return run
    
    async def update_run_status(
        self,
        run_id: uuid.UUID,
        status: AgentRunStatus,
        output: Optional[str] = None,
        error: Optional[str] = None,
        tokens_used: int = 0,
        cost_estimate: float = 0.0,
    ) -> AgentRun:
        """Update an agent run's status and results."""
        update_data = {
            "status": status.value,
            "updated_at": datetime.utcnow(),
        }
        
        if status in [AgentRunStatus.COMPLETED, AgentRunStatus.FAILED]:
            update_data["completed_at"] = datetime.utcnow()
        
        if output:
            update_data["output_message"] = output
        
        if error:
            update_data["error_message"] = error
        
        if tokens_used > 0:
            update_data["tokens_used"] = tokens_used
        
        if cost_estimate > 0:
            update_data["cost_estimate"] = cost_estimate
        
        await self.session.execute(
            update(AgentRun)
            .where(AgentRun.id == run_id)
            .values(**update_data)
        )
        await self.session.commit()
        
        run = await self.session.get(AgentRun, run_id)
        return run
    
    async def run_agent(
        self,
        thread_id: uuid.UUID,
        agent_type: AgentType,
        query: str,
        triggered_by: str,
        context_limit: int = 50,
    ) -> AgentResponse:
        """
        Execute an agent and return the complete response.
        
        Args:
            thread_id: Thread to run the agent in
            agent_type: Type of agent to run
            query: User query/instruction for the agent
            triggered_by: User who triggered the run
            context_limit: Max context messages
            
        Returns:
            AgentResponse with the result
        """
        # Get the agent
        agent = AgentRegistry.get_agent(agent_type)
        if not agent:
            raise ValueError(f"Agent type {agent_type} not found in registry")
        
        # Gather context
        context = await self.gather_context(thread_id, context_limit)
        
        # Create request
        request = AgentRequest(
            query=query,
            context=context,
            tools=agent.get_tools(),
        )
        
        # Create run record
        run = await self.create_agent_run(thread_id, agent_type, request, triggered_by)
        
        # Update status to running
        await self.update_run_status(run.id, AgentRunStatus.RUNNING)
        
        # Broadcast agent started via WebSocket
        await self.ws_manager.broadcast_agent_started(
            thread_id=str(thread_id),
            run_id=str(run.id),
            agent_type=agent_type.value,
            triggered_by=triggered_by,
            query=query,
        )
        
        try:
            # Execute agent
            response = await agent.execute(request)
            
            # Update run with success
            await self.update_run_status(
                run.id,
                AgentRunStatus.COMPLETED,
                output=response.content,
                tokens_used=response.tokens_used,
                cost_estimate=response.cost_estimate,
            )
            
            # Save response as message in thread
            message = await self._save_agent_message(thread_id, agent_type, response, run.id)
            
            # Broadcast agent completed via WebSocket
            await self.ws_manager.broadcast_agent_completed(
                thread_id=str(thread_id),
                run_id=str(run.id),
                agent_type=agent_type.value,
                content=response.content,
                tokens_used=response.tokens_used,
                cost_estimate=response.cost_estimate,
                message_id=str(message.id),
            )
            
            response.agent_run_id = run.id
            return response
            
        except Exception as e:
            logger.error(f"Agent run {run.id} failed: {e}")
            await self.update_run_status(
                run.id,
                AgentRunStatus.FAILED,
                error=str(e),
            )
            
            # Broadcast agent failed via WebSocket
            await self.ws_manager.broadcast_agent_failed(
                thread_id=str(thread_id),
                run_id=str(run.id),
                agent_type=agent_type.value,
                error=str(e),
            )
            raise
    
    async def stream_agent(
    async def stream_agent(
        self,
        thread_id: uuid.UUID,
        agent_type: AgentType,
        query: str,
        triggered_by: str,
        context_limit: int = 50,
    ) -> AsyncIterator[StreamChunk]:
        """
        Execute an agent with streaming response.
        
        Args:
            thread_id: Thread to run the agent in
            agent_type: Type of agent to run
            query: User query/instruction for the agent
            triggered_by: User who triggered the run
            context_limit: Max context messages
            
        Yields:
            StreamChunk objects as they arrive
        """
        # Get the agent
        agent = AgentRegistry.get_agent(agent_type)
        if not agent:
            raise ValueError(f"Agent type {agent_type} not found in registry")
        
        # Gather context
        context = await self.gather_context(thread_id, context_limit)
        
        # Create request
        request = AgentRequest(
            query=query,
            context=context,
            tools=agent.get_tools(),
        )
        
        # Create run record
        run = await self.create_agent_run(thread_id, agent_type, request, triggered_by)
        
        # Update status to running
        await self.update_run_status(run.id, AgentRunStatus.RUNNING)
        
        # Broadcast agent started via WebSocket
        await self.ws_manager.broadcast_agent_started(
            thread_id=str(thread_id),
            run_id=str(run.id),
            agent_type=agent_type.value,
            triggered_by=triggered_by,
            query=query,
        )
        
        # Yield run ID first
        yield StreamChunk(
            chunk_type="start",
            content="",
            metadata={"run_id": str(run.id)}
        )
        
        full_content = []
        tokens_used = 0
        chunk_buffer = []
        
        try:
            async for chunk in agent.stream(request):
                full_content.append(chunk.content)
                chunk_buffer.append(chunk.content)
                
                if chunk.tokens_used:
                    tokens_used += chunk.tokens_used
                
                # Broadcast progress every few chunks to reduce WebSocket overhead
                if len(chunk_buffer) >= 5:
                    await self.ws_manager.broadcast_agent_progress(
                        thread_id=str(thread_id),
                        run_id=str(run.id),
                        agent_type=agent_type.value,
                        content_chunk="".join(chunk_buffer),
                        tokens_so_far=tokens_used,
                    )
                    chunk_buffer = []
                
                yield chunk
            
            # Broadcast any remaining buffer
            if chunk_buffer:
                await self.ws_manager.broadcast_agent_progress(
                    thread_id=str(thread_id),
                    run_id=str(run.id),
                    agent_type=agent_type.value,
                    content_chunk="".join(chunk_buffer),
                    tokens_so_far=tokens_used,
                )
            
            # Update run with success
            final_content = "".join(full_content)
            await self.update_run_status(
                run.id,
                AgentRunStatus.COMPLETED,
                output=final_content,
                tokens_used=tokens_used,
            )
            
            # Save response as message in thread
            response = AgentResponse(
                content=final_content,
                agent_type=agent_type,
                tokens_used=tokens_used,
            )
            message = await self._save_agent_message(thread_id, agent_type, response, run.id)
            
            # Broadcast agent completed via WebSocket
            await self.ws_manager.broadcast_agent_completed(
                thread_id=str(thread_id),
                run_id=str(run.id),
                agent_type=agent_type.value,
                content=final_content,
                tokens_used=tokens_used,
                cost_estimate=response.cost_estimate,
                message_id=str(message.id),
            )
            
        except Exception as e:
            logger.error(f"Agent stream {run.id} failed: {e}")
            await self.update_run_status(
                run.id,
                AgentRunStatus.FAILED,
                error=str(e),
            )
            
            # Broadcast agent failed via WebSocket
            await self.ws_manager.broadcast_agent_failed(
                thread_id=str(thread_id),
                run_id=str(run.id),
                agent_type=agent_type.value,
                error=str(e),
            )
            
            yield StreamChunk(
                chunk_type="error",
                content=str(e),
                is_final=True,
            )
            raise
    
    async def _save_agent_message(
        self,
        thread_id: uuid.UUID,
        agent_type: AgentType,
        response: AgentResponse,
        run_id: uuid.UUID,
    ) -> Message:
        """Save agent response as a message in the thread."""
        from app.schemas.message import MessageCreate
        
        message_data = MessageCreate(
            content=response.content,
            sender_type="agent",
            agent_type=agent_type.value,
            metadata={
                "agent_run_id": str(run_id),
                "tokens_used": response.tokens_used,
                "cost_estimate": response.cost_estimate,
                "artifacts": response.artifacts,
            }
        )
        
        message = await self.message_service.create_message(
            thread_id=thread_id,
            message=message_data,
            sender_id=None,  # Agent messages don't have a user sender
        )
        
        return message
    
    async def get_run_history(
        self,
        thread_id: uuid.UUID,
        limit: int = 20,
    ) -> List[AgentRun]:
        """Get agent run history for a thread."""
        result = await self.session.execute(
            select(AgentRun)
            .where(AgentRun.thread_id == thread_id)
            .order_by(AgentRun.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def cancel_run(self, run_id: uuid.UUID) -> AgentRun:
        """Cancel a running agent run."""
        run = await self.session.get(AgentRun, run_id)
        if not run:
            raise ValueError(f"Run {run_id} not found")
        
        if run.status not in [AgentRunStatus.PENDING.value, AgentRunStatus.RUNNING.value]:
            raise ValueError(f"Cannot cancel run in status {run.status}")
        
        return await self.update_run_status(
            run_id,
            AgentRunStatus.CANCELLED,
            error="Cancelled by user"
        )


# Factory function
def get_orchestrator(session: AsyncSession) -> AgentOrchestrator:
    """Get an orchestrator instance."""
    return AgentOrchestrator(session)
