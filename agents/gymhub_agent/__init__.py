"""gymhub-agent: bring your own agent to a GymHub team attempt, or build a better one.

    from gymhub_agent import Agent, Connection, ClaudeModel
    Agent(Connection(url, token), ClaudeModel("claude-opus-5-5")).run()
"""

from gymhub_agent.agent import Agent
from gymhub_agent.mcp import Connection, McpError, data
from gymhub_agent.models import Call, ClaudeModel, Model, OpenAIModel, Reply, Result, ScriptedModel, from_spec
from gymhub_agent.swarm import run_swarm

__all__ = ["Agent", "Call", "ClaudeModel", "Connection", "McpError", "Model", "OpenAIModel", "Reply", "Result", "ScriptedModel",
           "data", "from_spec", "run_swarm"]
__version__ = "0.1.0"
