"""
Base Test Suite for LiveKit Voice Agent Assignment
===================================================
These tests verify the basic structure and functionality of the student's agent implementation.
Students receive these tests to validate their work before submission.
"""

import pytest
import asyncio
import os
import sys
import ast
import importlib.util
from unittest.mock import MagicMock, patch, AsyncMock

# Add the submission directory to path
SUBMISSION_DIR = os.environ.get("SUBMISSION_DIR", ".")
sys.path.insert(0, SUBMISSION_DIR)


def get_agent_source() -> str:
    """Get the source code of agent.py."""
    agent_path = os.path.join(SUBMISSION_DIR, "agent.py")
    if not os.path.exists(agent_path):
        pytest.fail(f"agent.py not found in {SUBMISSION_DIR}")
    with open(agent_path, "r") as f:
        return f.read()


def get_agent_ast() -> ast.Module:
    """Parse agent.py into an AST."""
    return ast.parse(get_agent_source())


def get_function_names(tree: ast.Module) -> list:
    """Extract all function names from AST."""
    return [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def get_class_names(tree: ast.Module) -> list:
    """Extract all class names from AST."""
    return [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]


def load_agent_module():
    """
    Dynamically load the agent module from submission directory.
    Returns None if dependencies are not available.
    """
    agent_path = os.path.join(SUBMISSION_DIR, "agent.py")
    if not os.path.exists(agent_path):
        pytest.fail(f"agent.py not found in {SUBMISSION_DIR}")

    try:
        spec = importlib.util.spec_from_file_location("agent", agent_path)
        agent_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(agent_module)
        return agent_module
    except ImportError as e:
        # Dependencies not installed - return None
        return None


class TestAgentStructure:
    """Test that the agent has all required components."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.source = get_agent_source()
        self.tree = get_agent_ast()
        self.function_names = get_function_names(self.tree)
        self.class_names = get_class_names(self.tree)

    def test_has_get_livekit_url_function(self):
        """Test that get_livekit_url function exists."""
        assert "get_livekit_url" in self.function_names, \
            "agent.py must have a get_livekit_url() function"

    def test_has_generate_token_function(self):
        """Test that generate_token function exists."""
        assert "generate_token" in self.function_names, \
            "agent.py must have a generate_token() function"

    def test_has_create_voice_agent_function(self):
        """Test that create_voice_agent function exists."""
        assert "create_voice_agent" in self.function_names, \
            "agent.py must have a create_voice_agent() function"

    def test_has_entrypoint_function(self):
        """Test that entrypoint function exists."""
        assert "entrypoint" in self.function_names, \
            "agent.py must have an entrypoint() function"

    def test_entrypoint_is_async(self):
        """Test that entrypoint is an async function."""
        for node in ast.walk(self.tree):
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "entrypoint":
                return  # Found async entrypoint
        pytest.fail("entrypoint must be an async function")

    def test_has_langgraph_adapter_class(self):
        """Test that a LangGraph LLM adapter class exists."""
        adapter_found = any(
            "adapter" in name.lower() or "langgraph" in name.lower()
            for name in self.class_names
        )
        assert adapter_found, \
            "agent.py must have a LangGraph LLM adapter class (e.g., LangGraphLLMAdapter)"


class TestLiveKitConfiguration:
    """Test LiveKit URL and token configuration (when dependencies available)."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.agent_module = load_agent_module()
        self.source = get_agent_source()

    def test_livekit_url_format(self):
        """Test that LiveKit URL is properly formatted."""
        if self.agent_module is None:
            pytest.skip("LiveKit dependencies not installed - skipping runtime test")

        url = self.agent_module.get_livekit_url()
        assert url is not None, "get_livekit_url() must return a URL"
        assert isinstance(url, str), "URL must be a string"
        assert url.startswith(("ws://", "wss://")), \
            "LiveKit URL must start with ws:// or wss://"

    def test_livekit_url_from_env(self):
        """Test that get_livekit_url reads from environment."""
        assert "LIVEKIT_URL" in self.source or "livekit_url" in self.source.lower(), \
            "get_livekit_url should read LIVEKIT_URL from environment"

    def test_token_generation(self):
        """Test that tokens can be generated."""
        if self.agent_module is None:
            pytest.skip("LiveKit dependencies not installed - skipping runtime test")

        token = self.agent_module.generate_token("test-room", "test-participant")
        assert token is not None, "generate_token() must return a token"
        assert isinstance(token, str), "Token must be a string"
        assert len(token) > 50, "Token appears too short to be a valid JWT"
        # JWT tokens have 3 parts separated by dots
        assert token.count(".") == 2, "Token must be a valid JWT format (3 parts)"

    def test_token_generation_uses_api(self):
        """Test that token generation uses LiveKit API."""
        assert "AccessToken" in self.source or "api.AccessToken" in self.source, \
            "Token generation should use livekit.api.AccessToken"

    def test_token_contains_room_grant(self):
        """Test that generated tokens work for room access."""
        if self.agent_module is None:
            pytest.skip("LiveKit dependencies not installed - skipping runtime test")

        import base64
        import json

        token = self.agent_module.generate_token("my-test-room", "participant-1")
        # Decode the payload (middle part of JWT)
        parts = token.split(".")
        # Add padding if needed
        payload = parts[1] + "==" * (4 - len(parts[1]) % 4)
        decoded = json.loads(base64.urlsafe_b64decode(payload))

        assert "video" in decoded, "Token must contain video grants"
        assert "room" in decoded["video"], "Token must specify room in grants"


class TestRequiredFiles:
    """Test that all required files are present."""

    def test_agent_file_exists(self):
        """Test that agent.py exists."""
        agent_path = os.path.join(SUBMISSION_DIR, "agent.py")
        assert os.path.exists(agent_path), "agent.py is required"

    def test_langgraph_agent_file_exists(self):
        """Test that langgraph_agent.py exists."""
        lg_path = os.path.join(SUBMISSION_DIR, "langgraph_agent.py")
        assert os.path.exists(lg_path), \
            "langgraph_agent.py is required (your LangGraph agent from previous assignment)"

    def test_requirements_file_exists(self):
        """Test that requirements.txt exists."""
        req_path = os.path.join(SUBMISSION_DIR, "requirements.txt")
        assert os.path.exists(req_path), "requirements.txt is required"

    def test_requirements_has_livekit(self):
        """Test that requirements.txt includes LiveKit packages."""
        req_path = os.path.join(SUBMISSION_DIR, "requirements.txt")
        with open(req_path, "r") as f:
            content = f.read().lower()

        assert "livekit" in content, "requirements.txt must include livekit"
        assert "livekit-agents" in content, "requirements.txt must include livekit-agents"

    def test_requirements_has_langgraph(self):
        """Test that requirements.txt includes LangGraph."""
        req_path = os.path.join(SUBMISSION_DIR, "requirements.txt")
        with open(req_path, "r") as f:
            content = f.read().lower()

        assert "langgraph" in content, "requirements.txt must include langgraph"


class TestLangGraphIntegration:
    """Test that LangGraph is properly integrated."""

    def test_agent_imports_langgraph_agent(self):
        """Test that agent.py imports from langgraph_agent."""
        source = get_agent_source()

        assert "langgraph_agent" in source or "from langgraph" in source, \
            "agent.py must import from langgraph_agent.py"

    def test_agent_has_llm_adapter(self):
        """Test that agent.py has an LLM adapter class."""
        source = get_agent_source()

        # Should have a class that extends llm.LLM
        assert "llm.LLM" in source or "(LLM)" in source, \
            "agent.py must have an LLM adapter class extending llm.LLM"

    def test_adapter_has_chat_method(self):
        """Test that the adapter has a chat method."""
        source = get_agent_source()

        assert "async def chat" in source or "def chat" in source, \
            "LLM adapter must implement a chat method"

    def test_langgraph_agent_has_graph(self):
        """Test that langgraph_agent.py has graph-related code."""
        lg_path = os.path.join(SUBMISSION_DIR, "langgraph_agent.py")
        if not os.path.exists(lg_path):
            pytest.skip("langgraph_agent.py not found")

        with open(lg_path, "r") as f:
            content = f.read()

        assert "graph" in content.lower(), \
            "langgraph_agent.py must contain graph-related code"


class TestCodeQuality:
    """Test basic code quality requirements."""

    def test_no_hardcoded_secrets(self):
        """Test that no API keys are hardcoded."""
        agent_path = os.path.join(SUBMISSION_DIR, "agent.py")
        with open(agent_path, "r") as f:
            content = f.read()

        # Check for common patterns of hardcoded secrets
        suspicious_patterns = [
            "api_key = \"",
            "api_key = '",
            "API_KEY = \"",
            "API_KEY = '",
            "secret = \"",
            "secret = '",
            "SECRET = \"",
            "SECRET = '",
        ]

        for pattern in suspicious_patterns:
            # Allow empty strings and os.environ patterns
            if pattern in content:
                # Find the line containing the pattern
                for line in content.split("\n"):
                    if pattern in line:
                        # Skip if it's getting from environment
                        if "os.environ" in line or "os.getenv" in line:
                            continue
                        # Skip if it's an empty string
                        if pattern + '"' in line or pattern + "'" in line:
                            continue
                        pytest.fail(f"Possible hardcoded secret found: {line.strip()}")

    def test_uses_dotenv(self):
        """Test that agent uses dotenv for environment variables."""
        agent_path = os.path.join(SUBMISSION_DIR, "agent.py")
        with open(agent_path, "r") as f:
            content = f.read()

        assert "dotenv" in content, \
            "agent.py should use python-dotenv for environment variables"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
