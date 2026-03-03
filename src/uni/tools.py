"""
Tool Calling System

Real tool execution support for UNI documents.
"""

import json
import subprocess
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional


class Tool(ABC):
    """Abstract base class for tools."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """Execute the tool with given parameters."""
        pass

    def get_schema(self) -> Dict[str, Any]:
        """Get JSON schema for the tool."""
        return {
            "name": self.name,
            "description": self.description,
        }


class CalculatorTool(Tool):
    """Calculator tool for math operations."""

    def __init__(self):
        super().__init__(
            name="calculator",
            description="Perform mathematical calculations",
        )

    def execute(self, expression: str) -> Dict[str, Any]:
        """Safely evaluate mathematical expression."""
        try:
            # Safe eval with limited globals
            allowed_names = {
                "abs": abs,
                "max": max,
                "min": min,
                "sum": sum,
                "pow": pow,
                "round": round,
            }
            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return {
                "success": True,
                "result": result,
                "expression": expression,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "expression": expression,
            }

    def get_schema(self) -> Dict[str, Any]:
        schema = super().get_schema()
        schema["parameters"] = {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate",
                },
            },
            "required": ["expression"],
        }
        return schema


class WebSearchTool(Tool):
    """Web search tool (mock implementation)."""

    def __init__(self):
        super().__init__(
            name="web_search",
            description="Search the web for information",
        )

    def execute(self, query: str, num_results: int = 5) -> Dict[str, Any]:
        """Mock web search."""
        # In real implementation, integrate with search API
        return {
            "success": True,
            "query": query,
            "results": [
                {"title": f"Result {i}", "url": f"https://example.com/{i}"}
                for i in range(num_results)
            ],
        }


class FileReadTool(Tool):
    """File reading tool."""

    def __init__(self, allowed_paths: Optional[List[str]] = None):
        super().__init__(
            name="file_read",
            description="Read file contents",
        )
        self.allowed_paths = allowed_paths or []

    def execute(self, path: str) -> Dict[str, Any]:
        """Read file if allowed."""
        # Check if path is allowed
        if self.allowed_paths and not any(
            path.startswith(allowed) for allowed in self.allowed_paths
        ):
            return {
                "success": False,
                "error": f"Path '{path}' not in allowed paths",
            }

        try:
            with open(path, "r") as f:
                content = f.read()
            return {
                "success": True,
                "path": path,
                "content": content,
                "size": len(content),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "path": path,
            }


class ShellTool(Tool):
    """Shell command execution tool."""

    def __init__(self, allowed_commands: Optional[List[str]] = None):
        super().__init__(
            name="shell",
            description="Execute shell commands",
        )
        self.allowed_commands = allowed_commands or []

    def execute(self, command: str, timeout: int = 30) -> Dict[str, Any]:
        """Execute shell command if allowed."""
        # Check if command is allowed
        if self.allowed_commands:
            cmd_base = command.split()[0]
            if cmd_base not in self.allowed_commands:
                return {
                    "success": False,
                    "error": f"Command '{cmd_base}' not allowed",
                }

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "success": result.returncode == 0,
                "command": command,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Command timed out after {timeout}s",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }


class ToolRegistry:
    """Registry for managing tools."""

    def __init__(self):
        self.tools: Dict[str, Tool] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        """Register built-in tools."""
        self.register(CalculatorTool())
        self.register(WebSearchTool())

    def register(self, tool: Tool):
        """Register a tool."""
        self.tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """Get tool by name."""
        return self.tools.get(name)

    def list_tools(self) -> List[str]:
        """List all tool names."""
        return list(self.tools.keys())

    def get_schemas(self) -> List[Dict[str, Any]]:
        """Get schemas for all tools."""
        return [tool.get_schema() for tool in self.tools.values()]

    def execute(self, name: str, **kwargs) -> Dict[str, Any]:
        """Execute a tool by name."""
        tool = self.get(name)
        if not tool:
            return {
                "success": False,
                "error": f"Tool '{name}' not found",
            }
        return tool.execute(**kwargs)


class ToolCallingEngine:
    """Engine for processing tool calls from LLM output."""

    def __init__(self, registry: Optional[ToolRegistry] = None):
        self.registry = registry or ToolRegistry()

    def parse_tool_calls(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse tool calls from LLM output.

        Supports formats:
        - JSON: {"tool": "name", "parameters": {...}}
        - XML: <tool name="name"><param>value</param></tool>
        - Markdown: ```tool\n{"name": "..."}\n```
        """
        tool_calls = []

        # Try JSON format
        try:
            data = json.loads(text)
            if isinstance(data, dict) and "tool" in data:
                tool_calls.append(data)
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "tool" in item:
                        tool_calls.append(item)
        except json.JSONDecodeError:
            pass

        # Try markdown code blocks
        import re

        code_blocks = re.findall(r"```(?:tool|json)?\n(.*?)\n```", text, re.DOTALL)
        for block in code_blocks:
            try:
                data = json.loads(block)
                if isinstance(data, dict) and "tool" in data:
                    tool_calls.append(data)
            except json.JSONDecodeError:
                pass

        return tool_calls

    def execute_tool_calls(
        self,
        tool_calls: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Execute parsed tool calls."""
        results = []

        for call in tool_calls:
            tool_name = call.get("tool") or call.get("name")
            parameters = call.get("parameters") or call.get("args") or {}

            result = self.registry.execute(tool_name, **parameters)
            results.append(
                {
                    "tool": tool_name,
                    "parameters": parameters,
                    "result": result,
                }
            )

        return results

    def process_llm_output(self, text: str) -> Dict[str, Any]:
        """
        Process LLM output, execute any tool calls, return combined result.

        Returns:
            Dict with original text, tool calls, and results
        """
        tool_calls = self.parse_tool_calls(text)

        if not tool_calls:
            return {
                "has_tool_calls": False,
                "original_text": text,
                "final_output": text,
            }

        results = self.execute_tool_calls(tool_calls)

        # Format results as context for follow-up
        tool_results_text = "\n\n".join(
            [
                f"Tool: {r['tool']}\nResult: {json.dumps(r['result'], indent=2)}"
                for r in results
            ]
        )

        return {
            "has_tool_calls": True,
            "original_text": text,
            "tool_calls": tool_calls,
            "tool_results": results,
            "tool_results_text": tool_results_text,
        }
