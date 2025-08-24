"""
Debug version of main.py to test individual components
"""
from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.mcp import MCPTools
import asyncio
import os

async def debug_agent() -> None:
    print("=== Starting Debug Agent ===")
    
    # Check if API key is available
    api_key = "AIzaSyDs60z0WzEeBIa2VzrZoGu131wVTAT6wLc"  # Hardcoded from main.py
    print(f"API Key available: {api_key is not None}")
    
    # Test MCP connection first
    print("=== Testing MCP Connection ===")
    try:
        # Use the virtual environment python
        venv_python = "/Users/vijay/Documents/00-Documents/Internship/Code/blockchain-mcp/.venv/bin/python"
        command = f"{venv_python} -m blockchain_vuln_analyzer"
        print(f"MCP Command: {command}")
        
        # Set the working directory for the command
        os.chdir("/Users/vijay/Documents/00-Documents/Internship/Code/blockchain-mcp")
        
        async with MCPTools(timeout_seconds=30, command=command) as mcp_tools:
            print("✓ MCP Tools connected successfully")
            
            # Test agent creation with MCP tools
            print("=== Testing Agent Creation ===")
            try:
                agent = Agent(
                    model=Gemini(id="gemini-2.5-flash", api_key=api_key),
                    description="Test agent for blockchain analysis",
                    tools=[mcp_tools],
                    show_tool_calls=True,
                )
                print("✓ Agent created successfully")
                
                # Test simple response
                print("=== Testing Agent Response ===")
                test_message = "List the available tools you have access to."
                response = await agent.arun(test_message)
                response_text = str(response) if hasattr(response, '__str__') else str(response)
                print(f"✓ Agent response: {response_text[:200]}...")
                
                # Test contract analysis
                print("=== Testing Contract Analysis ===")
                simple_contract = '''pragma solidity ^0.8.13;
contract SimpleTest {
    uint256 public value;
    function setValue(uint256 _value) public {
        value = _value;
    }
}'''
                
                analysis_message = f"Please analyze this simple smart contract for vulnerabilities using slither-analyze:\\n\\n{simple_contract}"
                analysis_response = await agent.arun(analysis_message)
                analysis_text = str(analysis_response) if hasattr(analysis_response, '__str__') else str(analysis_response)
                print(f"✓ Analysis response length: {len(analysis_text)}")
                print(f"Analysis preview: {analysis_text[:300]}...")
                
            except Exception as e:
                print(f"✗ Agent creation/response failed: {e}")
                import traceback
                traceback.print_exc()
    
    except Exception as e:
        print(f"✗ MCP connection failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Starting blockchain vulnerability analyzer debug...")
    asyncio.run(debug_agent())
    print("Debug completed.")
