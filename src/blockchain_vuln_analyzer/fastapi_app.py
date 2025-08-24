"""FastAPI backend exposing the agent-based smart contract analysis.

Provides an HTTP API so a separate UI can submit Solidity contracts and
receive vulnerability analysis produced by the existing LLM + MCP tools
workflow defined in `main.py`.

Environment:
  GEMINI_API_KEY: API key for Gemini model (required)

Endpoints:
  GET  /health                -> Basic health probe
  POST /analyze               -> Run full agent analysis (JSON body)

Future extensions (not yet implemented):
  - Streaming responses via Server-Sent Events or WebSockets
  - File upload endpoint mapping to contract_file processing
  - Cached analyses listing
"""

from __future__ import annotations

import os
import io
import shutil
import traceback
import logging
from contextlib import redirect_stdout
from typing import Optional, Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import re
from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.mcp import MCPTools
from .tools.manager import ToolManager

API_KEY_ENV = "GEMINI_API_KEY"


class AnalyzeRequest(BaseModel):
    contract_code: str = Field(..., description="Solidity source to analyze")
    prompt: Optional[str] = Field(
        None,
        description="Optional additional natural language instructions appended to the default request",
    )
    stream: bool = Field(
        False,
        description="(Reserved) If true will attempt streaming response (currently returns aggregated output)",
    )


class AnalyzeResponse(BaseModel):
    success: bool
    output: str
    model: str
    details: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class ToolAnalyzeRequest(BaseModel):
    tool: str = Field(..., description="slither-analyze | mythril-analyze | echidna-analyze")
    contract_code: Optional[str] = None
    contract_file: Optional[str] = None
    output_format: Optional[str] = None
    include_detectors: Optional[List[str]] = None
    exclude_detectors: Optional[List[str]] = None

class ToolAnalyzeResponse(BaseModel):
    success: bool
    tool: str
    result: Dict[str, Any]
    error: Optional[str] = None


def build_agent() -> Agent:
    api_key = os.getenv(API_KEY_ENV)
    if not api_key:
        raise RuntimeError(
            f"Missing {API_KEY_ENV}. Set environment variable with your Gemini API key before starting the server."
        )

    # Reuse description & instructions from main.py but keep minimal to avoid code duplication.
    description = (
        "Ethereum Smart Contract Security Analysis Agent leveraging Slither, Mythril and Echidna."
    )
    # NOTE: For brevity we don't duplicate the entire long instruction block; if that
    # needs to stay identical, consider refactoring main.py to export it.
    instructions = [
        "Run comprehensive vulnerability analysis on provided Solidity code using available MCP tools (slither-analyze, mythril-analyze, echidna-analyze). Provide summarized findings and recommended remediations."
    ]

    agent = Agent(
        model=Gemini(id="gemini-2.5-flash", api_key=api_key),
        description=description,
        instructions=instructions,
        markdown=True,
        search_knowledge=True,
        show_tool_calls=True,
    )
    return agent


app = FastAPI(title="Blockchain Vulnerability Analyzer API", version="0.1.0")
logger = logging.getLogger("blockchain_vuln_api")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

# Allow local dev frontends (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"  # consider removing '*' for stricter security
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    # Compose the message for the agent
    base_instruction = "Analyze this contract and list vulnerabilities (if any) with severity and remediation steps."
    full_prompt = f"{req.contract_code}\n\n{base_instruction}"
    if req.prompt:
        full_prompt += f"\nAdditional instructions: {req.prompt}"

    # Run agent within MCP tool context replicating main.py behavior
    try:
        # Determine available python executable (prefer python3 if plain python absent)
        py_exec = shutil.which("python") or shutil.which("python3")
        if not py_exec:
            raise RuntimeError("Neither 'python' nor 'python3' executable found in PATH for MCP command.")
        async with MCPTools(
            timeout_seconds=1000,
            # Use explicit python executable for MCP server command
            command=f"{py_exec} -m blockchain_vuln_analyzer",
        ) as mcp_tools:
            agent = build_agent()
            agent.tools = [mcp_tools]

            # Capture printed output from agent (since aprint_response prints to stdout)
            buf = io.StringIO()
            with redirect_stdout(buf):
                # Use non-streamed output so we can capture a single aggregated result
                await agent.aprint_response(full_prompt, stream=False)
            output_text = buf.getvalue().strip()
            # Remove ANSI escape sequences for clean JSON response
            output_text = re.sub(r"\x1B\[[0-?]*[ -/]*[@-~]", "", output_text)

        return AnalyzeResponse(
            success=True,
            output=output_text,
            model="gemini-2.5-flash",
        )
    except Exception as e:
        tb = traceback.format_exc()
        logger.error("/analyze failed: %s\n%s", e, tb)
        raise HTTPException(status_code=500, detail=f"{e} | trace: {tb.splitlines()[-1]}")


@app.post("/analyze/tool", response_model=ToolAnalyzeResponse)
async def analyze_tool(req: ToolAnalyzeRequest) -> ToolAnalyzeResponse:
    if not (req.contract_code or req.contract_file):
        raise HTTPException(status_code=400, detail="Provide contract_code or contract_file")
    manager = ToolManager()
    try:
        args: Dict[str, Any] = {}
        if req.contract_code:
            args["contract_code"] = req.contract_code
        if req.contract_file:
            args["contract_file"] = req.contract_file
        if req.output_format:
            args["output_format"] = req.output_format
        if req.include_detectors:
            args["include_detectors"] = req.include_detectors
        if req.exclude_detectors:
            args["exclude_detectors"] = req.exclude_detectors
        result = await manager.execute_tool(req.tool, args)
        return ToolAnalyzeResponse(success=result.get("success", False), tool=req.tool, result=result, error=result.get("error"))
    except Exception as e:
        tb = traceback.format_exc()
        logger.error("/analyze/tool failed: %s\n%s", e, tb)
        return ToolAnalyzeResponse(success=False, tool=req.tool, result={}, error=str(e))


def main() -> None:
    """Run a development uvicorn server.

    Example (from project root):
        uv run blockchain-vuln-analyzer-api
    or   uvicorn blockchain_vuln_analyzer.fastapi_app:app --reload
    """
    import uvicorn

    port = int(os.getenv("PORT", os.getenv("FASTAPI_PORT", "8000")))
    uvicorn.run(
        "blockchain_vuln_analyzer.fastapi_app:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("RELOAD", "false").lower() in {"1", "true", "yes"},
    )


if __name__ == "__main__":  # pragma: no cover
    main()
