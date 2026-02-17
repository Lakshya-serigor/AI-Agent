"""
Agent API endpoints for running AI agents in threads.
"""
import logging
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.core.database import get_session
from app.agents import (
    AgentOrchestrator,
    AgentRegistry,
    AgentType,
    get_orchestrator,
)
from app.schemas.agent import (
    AgentTypeEnum,
    AgentRunRequest,
    AgentRunResponse,
    AgentRunListResponse,
    AgentInfo,
    AgentCancelRequest,
    AgentCancelResponse,
    AgentStreamChunk,
    AgentRunStatusEnum,
)
from app.services.thread_service import ThreadService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/threads/{thread_id}/agents", tags=["agents"])

# Development mode - mock user
MOCK_USER_EMAIL = "dev@serigor.com"


async def verify_thread_access(
    thread_id: UUID,
    session: AsyncSession,
) -> None:
    """Verify user has access to the thread."""
    thread_service = ThreadService(session)
    thread = await thread_service.get_thread(thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")
    # In development, we allow all access
    # In production, add proper permission checks


@router.get("/available", response_model=list[AgentInfo])
async def list_available_agents():
    """
    List all available agents and their capabilities.
    """
    agents = AgentRegistry.list_agents()
    
    return [
        AgentInfo(
            type=AgentTypeEnum(agent.agent_type.value),
            name=agent.name,
            description=agent.description,
            capabilities=[tool.name for tool in agent.get_tools()],
        )
        for agent in agents
    ]


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    thread_id: UUID,
    request: AgentRunRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Run an agent in a thread.
    
    The agent will:
    1. Gather context from thread history
    2. Process the query
    3. Return a response (saved as a message in the thread)
    
    Use `stream: true` in the request for streaming responses.
    """
    await verify_thread_access(thread_id, session)
    
    if request.stream:
        raise HTTPException(
            status_code=400,
            detail="Use /run/stream endpoint for streaming responses"
        )
    
    orchestrator = get_orchestrator(session)
    
    try:
        agent_type = AgentType(request.agent_type.value)
        
        response = await orchestrator.run_agent(
            thread_id=thread_id,
            agent_type=agent_type,
            query=request.query,
            triggered_by=MOCK_USER_EMAIL,
            context_limit=request.context_limit,
        )
        
        # Get the run record
        run_history = await orchestrator.get_run_history(thread_id, limit=1)
        if run_history:
            run = run_history[0]
            return AgentRunResponse(
                id=run.id,
                thread_id=run.thread_id,
                agent_type=AgentTypeEnum(run.agent_type),
                status=AgentRunStatusEnum(run.status),
                input_message=run.input_message,
                output_message=run.output_message,
                error_message=run.error_message,
                tokens_used=run.tokens_used or 0,
                cost_estimate=run.cost_estimate or 0.0,
                triggered_by=run.triggered_by,
                created_at=run.created_at,
                completed_at=run.completed_at,
                metadata=run.metadata or {},
            )
        
        raise HTTPException(status_code=500, detail="Failed to retrieve agent run")
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Agent run failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/run/stream")
async def run_agent_stream(
    thread_id: UUID,
    request: AgentRunRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Run an agent with streaming response.
    
    Returns a Server-Sent Events (SSE) stream with chunks:
    - `start`: Initial chunk with run_id
    - `content`: Content chunks as they arrive
    - `end`: Final chunk indicating completion
    - `error`: Error chunk if something goes wrong
    """
    await verify_thread_access(thread_id, session)
    
    orchestrator = get_orchestrator(session)
    
    async def generate():
        try:
            agent_type = AgentType(request.agent_type.value)
            
            async for chunk in orchestrator.stream_agent(
                thread_id=thread_id,
                agent_type=agent_type,
                query=request.query,
                triggered_by=MOCK_USER_EMAIL,
                context_limit=request.context_limit,
            ):
                chunk_data = AgentStreamChunk(
                    chunk_type=chunk.chunk_type,
                    content=chunk.content,
                    is_final=chunk.is_final,
                    run_id=chunk.metadata.get("run_id") if chunk.metadata else None,
                    metadata=chunk.metadata or {},
                )
                yield f"data: {chunk_data.model_dump_json()}\n\n"
            
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            logger.error(f"Agent stream failed: {e}")
            error_chunk = AgentStreamChunk(
                chunk_type="error",
                content=str(e),
                is_final=True,
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/runs", response_model=AgentRunListResponse)
async def list_agent_runs(
    thread_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    agent_type: Optional[AgentTypeEnum] = None,
    status: Optional[AgentRunStatusEnum] = None,
    session: AsyncSession = Depends(get_session),
):
    """
    List agent runs for a thread.
    
    Supports filtering by agent type and status.
    """
    await verify_thread_access(thread_id, session)
    
    orchestrator = get_orchestrator(session)
    
    # Get all runs (we'll filter and paginate manually for now)
    all_runs = await orchestrator.get_run_history(thread_id, limit=1000)
    
    # Filter
    filtered_runs = all_runs
    if agent_type:
        filtered_runs = [r for r in filtered_runs if r.agent_type == agent_type.value]
    if status:
        filtered_runs = [r for r in filtered_runs if r.status == status.value]
    
    # Paginate
    total = len(filtered_runs)
    start = (page - 1) * page_size
    end = start + page_size
    page_runs = filtered_runs[start:end]
    
    return AgentRunListResponse(
        items=[
            AgentRunResponse(
                id=run.id,
                thread_id=run.thread_id,
                agent_type=AgentTypeEnum(run.agent_type),
                status=AgentRunStatusEnum(run.status),
                input_message=run.input_message,
                output_message=run.output_message,
                error_message=run.error_message,
                tokens_used=run.tokens_used or 0,
                cost_estimate=run.cost_estimate or 0.0,
                triggered_by=run.triggered_by,
                created_at=run.created_at,
                completed_at=run.completed_at,
                metadata=run.metadata or {},
            )
            for run in page_runs
        ],
        total=total,
        page=page,
        page_size=page_size,
        has_more=end < total,
    )


@router.get("/runs/{run_id}", response_model=AgentRunResponse)
async def get_agent_run(
    thread_id: UUID,
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """
    Get details of a specific agent run.
    """
    await verify_thread_access(thread_id, session)
    
    from app.models.agent_run import AgentRun
    
    run = await session.get(AgentRun, run_id)
    if not run or run.thread_id != thread_id:
        raise HTTPException(status_code=404, detail="Agent run not found")
    
    return AgentRunResponse(
        id=run.id,
        thread_id=run.thread_id,
        agent_type=AgentTypeEnum(run.agent_type),
        status=AgentRunStatusEnum(run.status),
        input_message=run.input_message,
        output_message=run.output_message,
        error_message=run.error_message,
        tokens_used=run.tokens_used or 0,
        cost_estimate=run.cost_estimate or 0.0,
        triggered_by=run.triggered_by,
        created_at=run.created_at,
        completed_at=run.completed_at,
        metadata=run.metadata or {},
    )


@router.post("/runs/{run_id}/cancel", response_model=AgentCancelResponse)
async def cancel_agent_run(
    thread_id: UUID,
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """
    Cancel a running or pending agent run.
    """
    await verify_thread_access(thread_id, session)
    
    orchestrator = get_orchestrator(session)
    
    try:
        run = await orchestrator.cancel_run(run_id)
        return AgentCancelResponse(
            run_id=run.id,
            status=AgentRunStatusEnum(run.status),
            message="Agent run cancelled successfully",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
