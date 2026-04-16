import json
from typing import Any
import anthropic
from mcp import ClientSession


class BaseAgent:
    """Base agent class providing an agentic loop with Confluence MCP tool access."""

    MODEL = "claude-opus-4-7"
    MAX_TOKENS = 8096
    MAX_TURNS = 20

    def __init__(
        self,
        client: anthropic.Anthropic,
        mcp_session: ClientSession,
        mcp_tools: list[dict],
    ):
        self.client = client
        self.mcp_session = mcp_session
        self.mcp_tools = mcp_tools

    async def _call_mcp_tool(self, tool_name: str, tool_input: dict) -> str:
        """Execute an MCP tool and return the stringified result."""
        result = await self.mcp_session.call_tool(tool_name, tool_input)
        if result.content:
            return "\n".join(
                block.text if hasattr(block, "text") else str(block)
                for block in result.content
            )
        return "(tool returned no content)"

    async def run_agent_loop(
        self,
        messages: list[dict],
        system_prompt: str,
        max_turns: int | None = None,
        verbose: bool = True,
    ) -> tuple[str, list[dict]]:
        """
        Drive the Claude agentic loop until end_turn or max_turns.

        Returns the final text output and the full message history.
        """
        max_turns = max_turns or self.MAX_TURNS

        for turn in range(max_turns):
            response = self.client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                system=system_prompt,
                tools=self.mcp_tools,
                messages=messages,
            )

            # Collect text from this turn
            text_output = "".join(
                block.text for block in response.content if hasattr(block, "text")
            )

            if response.stop_reason == "end_turn":
                return text_output, messages

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        if verbose:
                            preview = json.dumps(block.input)[:120]
                            print(f"    [tool] {block.name}({preview}...)")
                        result = await self._call_mcp_tool(block.name, block.input)
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            }
                        )

                messages = messages + [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": tool_results},
                ]
            else:
                # Unexpected stop reason – return what we have
                return text_output, messages

        return f"[max turns ({max_turns}) reached]", messages
