from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.mcp import MCPTools
import asyncio
from agno.playground import Playground
from contextlib import asynccontextmanager
from agno.storage.sqlite import SqliteStorage

from fastapi import FastAPI
from mcp import StdioServerParameters
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

agent_storage: str = "./tmp/agents.db"


server_params = StdioServerParameters(
    command="uv",
    args=["--directory", "/home/siddid/blockchain/mcp", "run", "blockchain-vuln-analyzer"],
)

def load_file(file_path: str) -> str:
    """Load instructions from a text file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        print(f"Warning: Instructions file '{file_path}' not found. Using default instructions.")
        return "Analyze the smart contract for security vulnerabilities."
    except Exception as e:
        print(f"Error reading instructions file: {e}")
        return "Analyze the smart contract for security vulnerabilities."

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MCP connection lifecycle inside a FastAPI app"""
    global mcp_tools

    # Startuplogic: connect to our MCP server
    mcp_tools = MCPTools(timeout_seconds=1000, server_params=server_params)
    await mcp_tools.connect()

    # Add the MCP tools to our Agent
    agent.tools = [mcp_tools]

    yield

    # Shutdown: Close MCP connection
    await mcp_tools.close()

# Get API key from environment variable or .env file
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError(
        "GEMINI_API_KEY is required. Please provide it via:\n"
        "1. .env file: echo 'GEMINI_API_KEY=your_key_here' > .env\n"
        "2. Environment variable: export GEMINI_API_KEY=your_key_here\n"
        "3. Docker run: docker run -e GEMINI_API_KEY=your_key_here\n"
        "Get your API key from: https://makersuite.google.com/app/apikey"
    )

agent = Agent(
    model=Gemini(id="gemini-2.5-flash", api_key=api_key),
    description=""" # Ethereum Smart Contract Security Analysis Agent

You are an intelligent security analysis agent specialized in detecting vulnerabilities in Ethereum smart contracts. Your primary objective is to analyze smart contracts using multiple security tools, provide comprehensive vulnerability assessments, and generate consistent security scores.""",
    instructions=[
        load_file(os.path.join(os.path.dirname(__file__), "instructions.txt"))
    ],
    markdown=True,
    show_tool_calls=True,
    storage=SqliteStorage(table_name="block-agent", db_file=agent_storage),
    add_datetime_to_instructions=True,
    add_history_to_messages=True,
    num_history_responses=5,
)



playground = Playground(agents=[agent])
app = playground.get_app(lifespan=lifespan)


if __name__ == "__main__":
    playground.serve("main:app", reload=True, port=7777, host="0.0.0.0")



#     asyncio.run(run_agent("""
#     pragma solidity ^0.8.13;

#     contract Exceptions {
#         uint256[8] myarray;
#         uint counter = 0;
#         function assert1() public pure {
#             uint256 i = 1;
#             assert(i == 0);
#         }
#         function counter_increase() public {
#             counter+=1;
#         }
#         function assert5(uint input_x) public view{
#             require(counter>2);
#             assert(input_x > 10);
#         }
#         function assert2() public pure {
#             uint256 i = 1;
#             assert(i > 0);
#         }
#         function assert3(uint256 input) public pure {
#             assert(input != 23);
#         }
#         function require_is_fine(uint256 input) public pure {
#             require(input != 23);
#         }
#         function this_is_fine(uint256 input) public pure {
#             if (input > 0) {
#                 uint256 i = 1/input;
#             }
#         }
#         function this_is_find_2(uint256 index) public view {
#             if (index < 8) {
#                 uint256 i = myarray[index];
#             }
#         }
#     }

# analyze this contract and find vulnerabilities, if any.
# """))