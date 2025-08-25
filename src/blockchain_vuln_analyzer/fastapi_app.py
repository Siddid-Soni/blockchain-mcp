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
import json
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


class Vulnerability(BaseModel):
    id: str
    severity: str  # 'critical', 'high', 'medium', 'low'
    title: str
    description: str
    line: Optional[int] = None
    exploitCode: str
    fixCode: str

class AnalyzeResponse(BaseModel):
    success: bool
    output: str
    model: str
    security_score: int
    vulnerabilities: List[Vulnerability]
    summary: Dict[str, int]  # counts by severity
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
        """Run comprehensive vulnerability analysis on provided Solidity code using available MCP tools (slither-analyze, mythril-analyze, echidna-analyze). 

CRITICAL REQUIREMENT: After completing your analysis, you MUST end your response with a valid JSON block that follows this EXACT format:

```json
{
  "security_score": 85,
  "summary": {
    "critical": 1,
    "high": 2, 
    "medium": 1,
    "low": 0
  },
  "vulnerabilities": [
    {
      "id": "vuln_1",
      "severity": "critical",
      "title": "Reentrancy Vulnerability",
      "description": "The withdraw function is vulnerable to reentrancy attacks because it makes an external call before updating the balance.",
      "line": 15,
      "exploitCode": "// Malicious contract can call withdraw repeatedly\ncontract Attacker {\n    function attack() external {\n        victim.withdraw();\n    }\n    fallback() external payable {\n        if (address(victim).balance > 0) {\n            victim.withdraw();\n        }\n    }\n}",
      "fixCode": "// Fix: Update state before external call\nfunction withdraw() public {\n    uint256 amount = balances[msg.sender];\n    require(amount > 0, \"No balance\");\n    balances[msg.sender] = 0; // Update state first\n    (bool success, ) = msg.sender.call{value: amount}(\"\");\n    require(success, \"Transfer failed\");\n}"
    }
  ],
  "detailed_analysis": "Optional additional analysis text"
}
```

Security Score Calculation:
- Start with 100 points
- Subtract: Critical (25 points each), High (15 points each), Medium (8 points each), Low (3 points each)
- Minimum score is 0

For each vulnerability found:
1. Use a unique ID starting with "vuln_"
2. Set severity to one of: "critical", "high", "medium", "low"
3. Provide a clear, concise title
4. Write a detailed description explaining the vulnerability and its impact
5. Include line numbers when available from tool output
6. Generate realistic, working exploit code that demonstrates the vulnerability
7. Provide concrete, working fix code with proper Solidity syntax

The JSON must be valid and parseable. Do not include any text after the JSON block."""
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


def parse_agent_response(output_text: str) -> Dict[str, Any]:
    """Parse the agent's response to extract structured JSON data."""
    # Remove ANSI escape sequences
    clean_text = re.sub(r"\x1B\[[0-?]*[ -/]*[@-~]", "", output_text)
    
    # Log the cleaned text for debugging
    logger.info(f"Cleaned agent output (first 500 chars): {clean_text[:500]}")
    
    # Try to find JSON in code blocks first
    json_code_block_match = re.search(r'```json\s*(\{[\s\S]*?\})\s*```', clean_text, re.DOTALL)
    if json_code_block_match:
        try:
            json_str = json_code_block_match.group(1).strip()
            parsed_data = json.loads(json_str)
            logger.info(f"Successfully parsed JSON from code block")
            return format_parsed_data(parsed_data)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from code block: {e}")
    
    # Try to find JSON in the response - look for the most complete JSON object
    json_patterns = [
        r'\{[^{}]*"security_score"[^{}]*"vulnerabilities"[^{}]*\}',  # Look for complete JSON
        r'\{[^{}]*"security_score"[^{}]*\}',  # Look for JSON with security_score
        r'\{[\s\S]*?"vulnerabilities"[\s\S]*?\}',  # Look for JSON with vulnerabilities
        r'\{[\s\S]*?\}',  # Any JSON object
    ]
    
    parsed_data = None
    for pattern in json_patterns:
        json_matches = re.finditer(pattern, clean_text, re.DOTALL)
        for match in json_matches:
            try:
                json_str = match.group(0)
                # Try to fix common JSON issues
                json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)  # Remove trailing commas
                json_str = re.sub(r'([{,]\s*)(\w+)(\s*:)', r'\1"\2"\3', json_str)  # Quote unquoted keys
                
                parsed_data = json.loads(json_str)
                logger.info(f"Successfully parsed JSON with pattern: {pattern[:50]}")
                break
            except json.JSONDecodeError as e:
                logger.debug(f"Failed to parse JSON attempt: {e}")
                continue
        if parsed_data:
            break
    
    if parsed_data:
        return format_parsed_data(parsed_data)
    
    # Fallback: try to extract basic information from text
    logger.warning("Falling back to text-based parsing")
    return fallback_text_parsing(clean_text)


def format_parsed_data(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """Format parsed JSON data into the expected structure."""
    # Validate required fields and set defaults
    result = {
        "security_score": int(parsed_data.get("security_score", 0)),
        "summary": parsed_data.get("summary", {"critical": 0, "high": 0, "medium": 0, "low": 0}),
        "vulnerabilities": [],
        "detailed_analysis": parsed_data.get("detailed_analysis", "")
    }
    
    # Ensure summary has all required keys
    summary = result["summary"]
    for key in ["critical", "high", "medium", "low"]:
        if key not in summary:
            summary[key] = 0
    
    # Parse vulnerabilities
    for vuln_data in parsed_data.get("vulnerabilities", []):
        vuln = Vulnerability(
            id=vuln_data.get("id", f"vuln_{len(result['vulnerabilities']) + 1}"),
            severity=vuln_data.get("severity", "medium"),
            title=vuln_data.get("title", "Unknown Vulnerability"),
            description=vuln_data.get("description", "No description provided"),
            line=vuln_data.get("line"),
            exploitCode=vuln_data.get("exploitCode", "// No exploit code provided"),
            fixCode=vuln_data.get("fixCode", "// No fix code provided")
        )
        result["vulnerabilities"].append(vuln)
    
    return result


def fallback_text_parsing(clean_text: str) -> Dict[str, Any]:
    """Fallback text-based parsing when JSON parsing fails."""
    # Enhanced text-based vulnerability detection
    vulnerabilities = []
    critical_issues = re.findall(r'(?i)(reentrancy|suicidal|suicide)', clean_text)
    high_issues = re.findall(r'(?i)(overflow|underflow|access control|unauthorized)', clean_text)
    medium_issues = re.findall(r'(?i)(unchecked|gas|loop|upgrade)', clean_text)
    low_issues = re.findall(r'(?i)(tx\.origin|style|naming)', clean_text)
    
    # Create vulnerability objects for detected issues
    vuln_id = 1
    for issue in critical_issues:
        vulnerabilities.append(Vulnerability(
            id=f"vuln_{vuln_id}",
            severity="critical",
            title=f"Critical Issue: {issue.title()}",
            description=f"Critical vulnerability related to {issue} detected in the contract.",
            exploitCode="// Critical exploit code would be provided here",
            fixCode="// Critical fix would be provided here"
        ))
        vuln_id += 1
    
    for issue in high_issues:
        vulnerabilities.append(Vulnerability(
            id=f"vuln_{vuln_id}",
            severity="high", 
            title=f"High Risk Issue: {issue.title()}",
            description=f"High severity vulnerability related to {issue} detected.",
            exploitCode="// High risk exploit code would be provided here",
            fixCode="// High risk fix would be provided here"
        ))
        vuln_id += 1
    
    # Calculate score based on detected vulnerabilities
    critical_count = len(critical_issues)
    high_count = len(high_issues) 
    medium_count = len(medium_issues)
    low_count = len(low_issues)
    
    security_score = max(0, 100 - (critical_count * 25 + high_count * 15 + medium_count * 8 + low_count * 3))
    
    return {
        "security_score": security_score,
        "summary": {"critical": critical_count, "high": high_count, "medium": medium_count, "low": low_count},
        "vulnerabilities": vulnerabilities,
        "detailed_analysis": clean_text
    }


app = FastAPI(title="Blockchain Vulnerability Analyzer API", version="0.1.0")
logger = logging.getLogger("blockchain_vuln_api")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

# Allow local dev frontends (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
            
            # Parse the structured response
            parsed_data = parse_agent_response(output_text)
            
            # Remove ANSI escape sequences for clean JSON response
            clean_output = re.sub(r"\x1B\[[0-?]*[ -/]*[@-~]", "", output_text)

        return AnalyzeResponse(
            success=True,
            output=clean_output,
            model="gemini-2.5-flash",
            security_score=parsed_data["security_score"],
            vulnerabilities=parsed_data["vulnerabilities"],
            summary=parsed_data["summary"]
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

    port = int(os.getenv("PORT", os.getenv("FASTAPI_PORT", "8005")))
    uvicorn.run(
        "blockchain_vuln_analyzer.fastapi_app:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("RELOAD", "false").lower() in {"1", "true", "yes"},
    )


if __name__ == "__main__":  # pragma: no cover
    main()
