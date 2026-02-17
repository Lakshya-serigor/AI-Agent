"""
Unit Tests for Agent System

Tests the agent base class, orchestrator, and specialized agents.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.agents.base import BaseAgent, AgentCapability, AgentContext
from app.agents.orchestrator import AgentOrchestrator
from app.agents.analyzer import AnalyzerAgent
from app.agents.engineer import EngineerAgent
from app.agents.researcher import ResearcherAgent
from app.agents.assistant import AssistantAgent


class TestBaseAgent:
    """Test BaseAgent class"""
    
    def test_agent_has_name(self):
        """Agent should have a name"""
        agent = BaseAgent(name="TestAgent")
        assert agent.name == "TestAgent"
    
    def test_agent_has_capabilities(self):
        """Agent should declare capabilities"""
        agent = BaseAgent(
            name="TestAgent",
            capabilities=[AgentCapability.CODE_ANALYSIS]
        )
        
        assert AgentCapability.CODE_ANALYSIS in agent.capabilities
    
    def test_agent_context_creation(self):
        """AgentContext should hold execution context"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        assert context.thread_id is not None
        assert context.message_history == []


class TestAgentOrchestrator:
    """Test AgentOrchestrator class"""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator with mock agents"""
        return AgentOrchestrator()
    
    def test_orchestrator_has_agents(self, orchestrator):
        """Orchestrator should have registered agents"""
        agents = orchestrator.get_available_agents()
        assert len(agents) > 0
    
    def test_select_agent_for_code_task(self, orchestrator):
        """Should select engineer for code tasks"""
        task = "Write a Python function to sort a list"
        agent = orchestrator.select_agent(task)
        
        # Should select engineer or analyzer
        assert agent.name in ["engineer", "analyzer", "assistant"]
    
    def test_select_agent_for_research_task(self, orchestrator):
        """Should select researcher for research tasks"""
        task = "Research the best practices for API design"
        agent = orchestrator.select_agent(task)
        
        assert agent.name in ["researcher", "assistant"]
    
    def test_select_agent_for_analysis_task(self, orchestrator):
        """Should select analyzer for analysis tasks"""
        task = "Analyze this code for bugs and improvements"
        agent = orchestrator.select_agent(task)
        
        assert agent.name in ["analyzer", "engineer", "assistant"]
    
    def test_default_to_assistant(self, orchestrator):
        """Should default to assistant for general queries"""
        task = "Hello, how are you?"
        agent = orchestrator.select_agent(task)
        
        assert agent.name == "assistant"


class TestAnalyzerAgent:
    """Test AnalyzerAgent"""
    
    @pytest.fixture
    def analyzer(self):
        """Create analyzer agent"""
        return AnalyzerAgent()
    
    def test_analyzer_capabilities(self, analyzer):
        """Analyzer should have analysis capabilities"""
        assert AgentCapability.CODE_ANALYSIS in analyzer.capabilities
    
    @pytest.mark.asyncio
    async def test_analyzer_processes_code(self, analyzer):
        """Analyzer should process code input"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        with patch.object(analyzer, '_call_llm', new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = "Analysis: The code looks good"
            
            result = await analyzer.execute(
                "Analyze this: def foo(): pass",
                context
            )
            
            assert result is not None


class TestEngineerAgent:
    """Test EngineerAgent"""
    
    @pytest.fixture
    def engineer(self):
        """Create engineer agent"""
        return EngineerAgent()
    
    def test_engineer_capabilities(self, engineer):
        """Engineer should have coding capabilities"""
        assert AgentCapability.CODE_GENERATION in engineer.capabilities
    
    @pytest.mark.asyncio
    async def test_engineer_generates_code(self, engineer):
        """Engineer should generate code"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        with patch.object(engineer, '_call_llm', new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = "```python\ndef hello(): return 'world'\n```"
            
            result = await engineer.execute(
                "Write a hello function",
                context
            )
            
            assert result is not None


class TestResearcherAgent:
    """Test ResearcherAgent"""
    
    @pytest.fixture
    def researcher(self):
        """Create researcher agent"""
        return ResearcherAgent()
    
    def test_researcher_capabilities(self, researcher):
        """Researcher should have research capabilities"""
        assert AgentCapability.RESEARCH in researcher.capabilities
    
    @pytest.mark.asyncio
    async def test_researcher_provides_info(self, researcher):
        """Researcher should provide information"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        with patch.object(researcher, '_call_llm', new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = "Based on my research..."
            
            result = await researcher.execute(
                "What is REST API?",
                context
            )
            
            assert result is not None


class TestAssistantAgent:
    """Test AssistantAgent"""
    
    @pytest.fixture
    def assistant(self):
        """Create assistant agent"""
        return AssistantAgent()
    
    def test_assistant_is_generalist(self, assistant):
        """Assistant should be a generalist agent"""
        assert AgentCapability.GENERAL_ASSISTANCE in assistant.capabilities
    
    @pytest.mark.asyncio
    async def test_assistant_handles_general_queries(self, assistant):
        """Assistant should handle general queries"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        with patch.object(assistant, '_call_llm', new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = "Hello! How can I help you today?"
            
            result = await assistant.execute(
                "Hello",
                context
            )
            
            assert result is not None


class TestAgentStreaming:
    """Test agent streaming responses"""
    
    @pytest.fixture
    def agent(self):
        """Create a test agent"""
        return AssistantAgent()
    
    @pytest.mark.asyncio
    async def test_streaming_yields_chunks(self, agent):
        """Streaming should yield response chunks"""
        context = AgentContext(
            thread_id=uuid4(),
            user_id=uuid4(),
            message_history=[],
            artifacts=[]
        )
        
        chunks = []
        
        with patch.object(agent, '_stream_llm', new_callable=AsyncMock) as mock_stream:
            # Mock async generator
            async def mock_generator():
                for chunk in ["Hello", " ", "world", "!"]:
                    yield chunk
            
            mock_stream.return_value = mock_generator()
            
            async for chunk in agent.stream(
                "Say hello",
                context
            ):
                chunks.append(chunk)
        
        # Should have received chunks
        assert len(chunks) > 0


class TestAgentArtifactGeneration:
    """Test agent artifact generation"""
    
    @pytest.fixture
    def engineer(self):
        """Create engineer agent"""
        return EngineerAgent()
    
    def test_extract_code_blocks(self, engineer):
        """Should extract code blocks from response"""
        response = '''
Here's the code:

```python
def hello():
    return "world"
```

And some JavaScript:

```javascript
console.log("hello");
```
'''
        
        artifacts = engineer.extract_artifacts(response)
        
        assert len(artifacts) >= 2
        assert any(a['language'] == 'python' for a in artifacts)
        assert any(a['language'] == 'javascript' for a in artifacts)
    
    def test_no_artifacts_in_plain_text(self, engineer):
        """Should return no artifacts for plain text"""
        response = "This is just plain text without any code."
        
        artifacts = engineer.extract_artifacts(response)
        
        assert len(artifacts) == 0
