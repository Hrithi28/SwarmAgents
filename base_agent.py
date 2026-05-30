"""
SwarmIQ - Base Agent Class
All agents inherit from this base class.
"""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING = "waiting"


class AgentRole(str, Enum):
    ORCHESTRATOR = "orchestrator"
    WEB_SCRAPER = "web_scraper"
    COMPETITOR_ANALYST = "competitor_analyst"
    TREND_ANALYST = "trend_analyst"
    SENTIMENT_ANALYST = "sentiment_analyst"
    REPORT_WRITER = "report_writer"


@dataclass
class AgentMessage:
    """Message passed between agents in the swarm."""
    sender: str
    receiver: str
    content: Any
    message_type: str  # "task", "result", "error", "status"
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "message_type": self.message_type,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }


@dataclass
class AgentResult:
    """Result produced by an agent after completing its task."""
    agent_name: str
    agent_role: str
    success: bool
    data: Any
    error: Optional[str] = None
    execution_time: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    tokens_used: int = 0

    def to_dict(self):
        return {
            "agent_name": self.agent_name,
            "agent_role": self.agent_role,
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "execution_time": self.execution_time,
            "timestamp": self.timestamp,
            "tokens_used": self.tokens_used
        }


class BaseAgent(ABC):
    """
    Abstract base class for all SwarmIQ agents.
    Each agent has a specialized role and communicates via the message bus.
    """

    def __init__(
        self,
        name: str,
        role: AgentRole,
        llm_client=None,
        max_retries: int = 3,
        timeout: int = 60
    ):
        self.name = name
        self.role = role
        self.llm_client = llm_client
        self.max_retries = max_retries
        self.timeout = timeout
        self.status = AgentStatus.IDLE
        self.message_history: List[AgentMessage] = []
        self.results: List[AgentResult] = []
        self._start_time: Optional[float] = None

    async def execute(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task with retry logic and timing."""
        self.status = AgentStatus.RUNNING
        self._start_time = time.time()
        last_error = None

        for attempt in range(self.max_retries):
            try:
                logger.info(f"[{self.name}] Attempt {attempt + 1}/{self.max_retries} for task: {task.get('type', 'unknown')}")
                result = await asyncio.wait_for(
                    self._execute_task(task),
                    timeout=self.timeout
                )
                execution_time = time.time() - self._start_time
                result.execution_time = execution_time
                self.status = AgentStatus.COMPLETED
                self.results.append(result)
                logger.info(f"[{self.name}] Completed in {execution_time:.2f}s")
                return result

            except asyncio.TimeoutError:
                last_error = f"Task timed out after {self.timeout}s"
                logger.warning(f"[{self.name}] Timeout on attempt {attempt + 1}")
            except Exception as e:
                last_error = str(e)
                logger.error(f"[{self.name}] Error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff

        self.status = AgentStatus.FAILED
        execution_time = time.time() - self._start_time
        failed_result = AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=False,
            data=None,
            error=last_error,
            execution_time=execution_time
        )
        self.results.append(failed_result)
        return failed_result

    @abstractmethod
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Subclasses implement their specific logic here."""
        pass

    async def call_llm(self, system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
        """Call the Azure OpenAI LLM with the given prompts."""
        if self.llm_client is None:
            # Mock response for development/testing
            return self._mock_llm_response(system_prompt, user_prompt)

        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            response_format = {"type": "json_object"} if json_mode else {"type": "text"}

            response = await self.llm_client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                response_format=response_format,
                temperature=0.3,
                max_tokens=2000
            )
            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"[{self.name}] LLM call failed: {e}")
            raise

    def _mock_llm_response(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a structured mock response for testing without API keys."""
        topic = user_prompt[:50] if user_prompt else "unknown topic"
        return json.dumps({
            "mock": True,
            "agent": self.name,
            "note": "Configure AZURE_OPENAI_API_KEY for real responses",
            "topic": topic,
            "data": f"[Mock data from {self.name} for: {topic}]"
        })

    def get_status(self) -> Dict:
        return {
            "name": self.name,
            "role": self.role.value,
            "status": self.status.value,
            "results_count": len(self.results)
        }
