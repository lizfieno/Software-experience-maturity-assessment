"""
Content Marketing Pipeline Orchestrator
Coordinates the ContentCreatorAgent and ContentEditorAgent in a create → review → refine loop.
"""

import asyncio
import os
from typing import Any

import anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .content_creator import ContentCreatorAgent
from .content_editor import ContentEditorAgent


def _divider(label: str = "", width: int = 64) -> str:
    if label:
        pad = max(0, width - len(label) - 2)
        return f"{'─' * (pad // 2)} {label} {'─' * (pad - pad // 2)}"
    return "─" * width


async def _load_mcp_tools(session: ClientSession) -> list[dict]:
    """Convert MCP tool definitions into the format expected by the Anthropic SDK."""
    tools_result = await session.list_tools()
    return [
        {
            "name": t.name,
            "description": t.description or "",
            "input_schema": t.inputSchema or {"type": "object", "properties": {}},
        }
        for t in tools_result.tools
    ]


async def run_content_pipeline(
    brief: str,
    max_iterations: int = 3,
    confluence_server_command: str = "npx",
    confluence_server_args: list[str] | None = None,
) -> dict[str, Any]:
    """
    Run the full pendo.io content creation and editorial pipeline.

    Args:
        brief:                     The content brief.
        max_iterations:            Maximum create → review cycles before force-stopping.
        confluence_server_command: Command to launch the Confluence MCP server.
        confluence_server_args:    Args for the MCP server command.

    Returns:
        {
            "status":     "approved" | "max_iterations_reached",
            "iterations": <int>,
            "final_assessment": <str>,
        }
    """
    if confluence_server_args is None:
        confluence_server_args = ["-y", "@modelcontextprotocol/server-confluence"]

    client = anthropic.Anthropic()

    server_params = StdioServerParameters(
        command=confluence_server_command,
        args=confluence_server_args,
        env={
            # Support both common env-var naming conventions
            "CONFLUENCE_BASE_URL": os.environ.get("CONFLUENCE_URL", ""),
            "CONFLUENCE_URL": os.environ.get("CONFLUENCE_URL", ""),
            "CONFLUENCE_EMAIL": os.environ.get("CONFLUENCE_USERNAME", ""),
            "CONFLUENCE_USERNAME": os.environ.get("CONFLUENCE_USERNAME", ""),
            "CONFLUENCE_API_TOKEN": os.environ.get("CONFLUENCE_API_TOKEN", ""),
            "CONFLUENCE_SPACE_KEY": os.environ.get("CONFLUENCE_SPACE_KEY", ""),
        },
    )

    print(_divider("PENDO.IO CONTENT MARKETING PIPELINE"))
    print(f"Brief:\n{brief.strip()}")
    print(_divider())

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            mcp_tools = await _load_mcp_tools(session)
            print(f"Confluence MCP connected — {len(mcp_tools)} tools available\n")

            creator = ContentCreatorAgent(client, session, mcp_tools)
            editor = ContentEditorAgent(client, session, mcp_tools)

            feedback: str | None = None
            last_assessment = ""

            for iteration in range(1, max_iterations + 1):
                print(_divider(f"ITERATION {iteration} / {max_iterations}"))

                # ── Creator ──────────────────────────────────────────────
                mode = "Revising" if feedback else "Creating"
                print(f"\n[Creator] {mode} content...")
                creator_output = await creator.create(brief, feedback)
                print(f"\nCreator summary:\n{creator_output}\n")

                # ── Editor ───────────────────────────────────────────────
                print(f"[Editor] Reviewing draft (iteration {iteration})...")
                review = await editor.review(brief, iteration)
                last_assessment = review["assessment"]

                score_str = f"  Score: {review['score']}/100" if review["score"] else ""
                decision = "APPROVED ✓" if review["approved"] else "REVISE ✗"
                print(f"\nEditor decision: {decision}{score_str}")
                print(f"\nFull assessment:\n{last_assessment}\n")

                if review["approved"]:
                    print(_divider("CONTENT APPROVED"))
                    print("Final content saved to Confluence as FINAL: ...")
                    print(_divider())
                    return {
                        "status": "approved",
                        "iterations": iteration,
                        "final_assessment": last_assessment,
                    }

                feedback = last_assessment
                if iteration < max_iterations:
                    print(f"Sending feedback to creator for iteration {iteration + 1}...\n")

    print(_divider("MAX ITERATIONS REACHED"))
    print("Final version saved to Confluence. Manual editorial review required.")
    print(_divider())
    return {
        "status": "max_iterations_reached",
        "iterations": max_iterations,
        "final_assessment": last_assessment,
    }
