# Blockchain Vulnerability Analyzer

A comprehensive blockchain vulnerability analysis tool that combines multiple security analysis frameworks (Mythril, Slither, and Echidna) to detect vulnerabilities in Ethereum smart contracts.

## 🔧 Features

- **Multi-Tool Analysis**: Integrates Mythril, Slither, and Echidna for comprehensive vulnerability detection
- **MCP Server**: Model Context Protocol server for integration with AI assistants
- **HTTP API**: RESTful API for web-based integrations
- **AI Agent**: Intelligent analysis agent powered by Google Gemini
- **Docker Support**: Fully containerized with all security tools pre-installed
- **Property-Based Testing**: Uses Echidna for advanced property-based testing

## 🛠 Security Tools Included

### 1. Mythril
- **Purpose**: Symbolic execution and taint analysis
- **Strengths**: Integer overflow/underflow, reentrancy, access control
- **Detection Types**: Arithmetic vulnerabilities, state corruption

### 2. Slither
- **Purpose**: Static analysis with comprehensive vulnerability detection
- **Strengths**: Broad vulnerability coverage, fast analysis
- **Detection Types**: Reentrancy, suicidal contracts, tx.origin usage, gas optimization

### 3. Echidna
- **Purpose**: Property-based fuzzing and invariant testing
- **Strengths**: Complex business logic testing, state corruption detection
- **Detection Types**: Invariant violations, economic exploits, edge cases

## 🚀 Quick Start with Docker

### Prerequisites
- Docker (20.10+)
- Docker Compose (2.0+)

### Setup

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd blockchain-mcp
   ./setup.sh
   ```

2. **Configuration**:
   - Edit `.env` file to add your Google API key for AI agent functionality
   - Place contract files in `./contracts/` directory

### Running the Application

#### MCP Server Mode
```bash
docker-compose --profile mcp up
```
Runs as an MCP (Model Context Protocol) server for AI assistant integration.

#### HTTP Server Mode
```bash
docker-compose --profile http up
```
Starts HTTP server on `http://localhost:8000` with REST API endpoints.

#### AI Agent Mode
```bash
docker-compose --profile agent up
```
Runs the intelligent analysis agent (requires Google API key in `.env`).

#### Interactive Shell
```bash
docker-compose --profile debug up
```
Opens an interactive shell for debugging and manual tool usage.

## 📊 Usage Examples

### 1. Analyzing a Smart Contract

Place your Solidity file in the `contracts/` directory:

```solidity
// contracts/MyContract.sol
pragma solidity ^0.8.19;

contract VulnerableContract {
    mapping(address => uint256) public balances;
    
    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount);
        
        // Vulnerable to reentrancy
        (bool success,) = msg.sender.call{value: amount}("");
        require(success);
        
        balances[msg.sender] -= amount;
    }
}
```

### 2. Run Analysis via HTTP API

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "contract_code": "pragma solidity ^0.8.19; contract Test { ... }",
    "tools": ["mythril", "slither", "echidna"]
  }'
```

### 3. Using Individual Tools

```bash
# Inside the container
docker exec -it blockchain-analyzer-shell bash

# Run Mythril
myth analyze /app/contracts/MyContract.sol

# Run Slither
slither /app/contracts/MyContract.sol

# Run Echidna
echidna /app/contracts/MyContract.sol
```

## 🏗 Architecture

```
blockchain-mcp/
├── src/blockchain_vuln_analyzer/
│   ├── server.py              # MCP server implementation
│   ├── tools/
│   │   ├── manager.py         # Tool coordination
│   │   ├── mythril_tool.py    # Mythril integration
│   │   ├── slither_tool.py    # Slither integration
│   │   ├── echidna_tool.py    # Echidna integration
│   │   └── base.py           # Base tool class
├── main.py                   # AI agent entry point
├── Dockerfile               # Multi-stage container build
├── docker-compose.yml       # Service orchestration
└── setup.sh                # Automated setup script
```

## 🔍 Analysis Capabilities

### Vulnerability Detection Matrix

| Vulnerability Type | Slither | Mythril | Echidna | Primary Tool |
|-------------------|---------|---------|---------|--------------|
| Suicidal Contracts | ✓ | ✓ | ✗ | Slither |
| Integer Overflow/Underflow | ✗ | ✓ | ✓ | Mythril |
| Reentrancy | ✓ | ✓ | ✓ | Slither |
| Access Control | ✓ | ✗ | ✓ | Slither |
| State Corruption | ✗ | ✓ | ✓ | Echidna |
| Economic Exploits | ✗ | ✗ | ✓ | Echidna |

### Security Scoring Framework

- **Critical (10 points)**: Suicidal contracts, severe reentrancy, invariant violations
- **High (8 points)**: Integer overflow, frozen ether, access control violations
- **Medium (5 points)**: Unchecked returns, upgrade vulnerabilities
- **Low (2 points)**: Gas optimization, tx.origin usage
- **Info (1 point)**: Style and best practice violations

## 🛡 Security Best Practices

### Recommended Analysis Workflow

1. **Initial Scan**: Run Slither for comprehensive static analysis
2. **Arithmetic Check**: Use Mythril for overflow/underflow detection
3. **Property Testing**: Deploy Echidna for invariant verification
4. **Manual Review**: Examine flagged issues in context

### Tool Selection Guidelines

- **Simple Contracts**: Slither only
- **Financial Logic**: Slither + Mythril + Echidna
- **Complex State**: Slither + Echidna
- **Arithmetic Heavy**: Slither + Mythril

## 🔧 Configuration

### Environment Variables

```bash
# Required for AI agent
GOOGLE_API_KEY=your-gemini-api-key

# Tool timeouts (seconds)
MYTHRIL_TIMEOUT=300
SLITHER_TIMEOUT=120
ECHIDNA_TIMEOUT=60

# Echidna settings
ECHIDNA_TEST_LIMIT=50000
ECHIDNA_SEQ_LEN=100

# Server settings
HTTP_HOST=0.0.0.0
HTTP_PORT=8000
```

### Custom Tool Configuration

Tools can be configured through the MCP server or HTTP API:

```json
{
  "mythril": {
    "analysis_mode": "deep",
    "max_depth": 20
  },
  "slither": {
    "exclude_detectors": ["naming-convention"],
    "output_format": "json"
  },
  "echidna": {
    "test_mode": "assertion",
    "timeout": 120,
    "test_limit": 100000
  }
}
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
docker exec -it blockchain-analyzer-shell python -m pytest

# Run specific test
docker exec -it blockchain-analyzer-shell python test_comprehensive.py
```

## 🐛 Troubleshooting

### Common Issues

1. **Tools not found**:
   ```bash
   # Verify tool installation
   docker exec -it blockchain-analyzer-shell /app/healthcheck.sh
   ```

2. **Analysis timeouts**:
   - Increase timeout values in `.env`
   - Use quick analysis mode for large contracts

3. **Memory issues**:
   - Increase Docker memory allocation
   - Use smaller test limits for Echidna

### Debug Mode

Access the container shell for debugging:

```bash
docker-compose --profile debug up
# Or
docker run -it --rm blockchain-analyzer:latest bash
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure Docker build passes
5. Submit a pull request

## 📄 License

[Add your license information here]

## 🔗 Resources

- [Mythril Documentation](https://mythril-classic.readthedocs.io/)
- [Slither Documentation](https://github.com/crytic/slither)
- [Echidna Documentation](https://github.com/crytic/echidna)
- [Model Context Protocol](https://github.com/modelcontextprotocol)

## 📞 Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/your-repo/issues)
- Documentation: Check the `/docs` directory
- Docker logs: `docker-compose logs`