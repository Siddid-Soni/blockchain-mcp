# Docker Setup Summary

This document provides a complete overview of the Dockerized Blockchain Vulnerability Analyzer application.

## 📦 What's Been Dockerized

### Core Application Components
- **Blockchain Vulnerability Analyzer MCP Server** - Model Context Protocol server
- **HTTP API Server** - REST API for web integrations  
- **AI Agent** - Intelligent analysis agent with Google Gemini
- **Security Analysis Tools** - Mythril, Slither, and Echidna

### Security Tools Included
1. **Mythril** - Symbolic execution and taint analysis
2. **Slither** - Static analysis framework
3. **Echidna** - Property-based fuzzing tool
4. **Solidity Compiler (solc)** - Smart contract compilation
5. **crytic-compile** - Compilation framework

## 🗂 File Structure

```
blockchain-mcp/
├── Dockerfile                     # Multi-stage Docker build
├── docker-compose.yml             # Service orchestration
├── .dockerignore                  # Build optimization
├── setup.sh                       # Automated setup script
├── Makefile                       # Common operations
├── .env.example                   # Environment template
├── test_docker_integration.py     # Integration tests
├── contracts/                     # Sample contracts
│   ├── VulnerableContract.sol    # Test contract with vulnerabilities
│   └── SecureContract.sol        # Secure contract examples
├── docs/
│   └── DOCKER_GUIDE.md           # Comprehensive guide
├── src/                          # Application source
└── results/                      # Analysis outputs (mounted)
```

## 🚀 Quick Start Commands

### Initial Setup
```bash
# Automated setup (recommended)
./setup.sh

# Manual setup
make setup

# Build only
make build
```

### Running Services
```bash
# MCP Server
make run-mcp
# or
docker-compose --profile mcp up

# HTTP API Server  
make run-http
# or
docker-compose --profile http up

# AI Agent
make run-agent
# or
docker-compose --profile agent up

# Debug Shell
make run-shell
# or
docker-compose --profile debug up
```

### Quick Analysis
```bash
# Analyze sample contract
make analyze-sample

# Individual tools
make quick-slither
make quick-mythril  
make quick-echidna

# Verify tools
make verify-tools
```

## 🐳 Docker Image Details

### Base Image
- **Python 3.11 Slim** - Optimized for security tools
- **Multi-stage build** - Efficient layer caching
- **Non-root user** - Security best practices

### Installed Tools
- **System packages**: build tools, Git, Node.js, Go, Rust
- **Python packages**: All dependencies from pyproject.toml
- **Security tools**: Mythril, Slither, Echidna, solc-select
- **Package manager**: uv for fast Python package management

### Image Size Optimization
- Multi-stage build reduces final image size
- .dockerignore excludes unnecessary files
- Package cleanup removes build artifacts

## 🔧 Configuration Options

### Environment Variables
```bash
# Core settings
GOOGLE_API_KEY=your-api-key          # Required for AI agent
APP_DIRECTORY=/app                   # Application directory
PYTHONUNBUFFERED=1                   # Python output buffering

# Tool timeouts (seconds)
MYTHRIL_TIMEOUT=300                  # Mythril analysis timeout
SLITHER_TIMEOUT=120                  # Slither analysis timeout  
ECHIDNA_TIMEOUT=60                   # Echidna testing timeout

# Echidna configuration
ECHIDNA_TEST_LIMIT=50000            # Number of test sequences
ECHIDNA_SEQ_LEN=100                 # Transaction sequence length
ECHIDNA_WORKERS=1                   # Parallel workers

# Server settings
HTTP_HOST=0.0.0.0                   # HTTP server bind address
HTTP_PORT=8000                      # HTTP server port

# Resource limits
MAX_CONCURRENT_ANALYSES=3           # Concurrent analysis limit
MAX_FILE_SIZE=10485760              # Max upload size (10MB)
```

### Volume Mounts
```yaml
volumes:
  - ./results:/app/results          # Analysis results persistence
  - ./contracts:/app/contracts      # Contract files input
  - ./temp:/app/temp               # Temporary files
```

## 🎯 Service Modes

### 1. MCP Server Mode
**Purpose**: Integration with AI assistants and MCP clients
**Port**: None (stdio communication)
**Usage**: AI assistant tools, automated analysis
```bash
docker-compose --profile mcp up
```

### 2. HTTP Server Mode  
**Purpose**: REST API for web applications
**Port**: 8000
**Endpoints**: `/analyze`, `/health`, `/docs`
**Usage**: Web integrations, API clients
```bash
docker-compose --profile http up
```

### 3. AI Agent Mode
**Purpose**: Intelligent automated analysis
**Requirements**: Google API key
**Usage**: Autonomous contract analysis with AI insights
```bash
docker-compose --profile agent up
```

### 4. Debug Mode
**Purpose**: Development and troubleshooting
**Shell**: Interactive bash
**Usage**: Manual tool execution, debugging
```bash
docker-compose --profile debug up
```

## 📊 Sample Analysis Workflow

### 1. Prepare Contract
```bash
# Place contract in contracts directory
echo 'pragma solidity ^0.8.19; contract Test { ... }' > contracts/MyContract.sol
```

### 2. Run Analysis
```bash
# All tools via HTTP API
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"contract_file": "/app/contracts/MyContract.sol"}'

# Individual tool via command line
docker exec -it blockchain-analyzer-shell slither /app/contracts/MyContract.sol
```

### 3. Review Results
```bash
# Check results directory
ls -la results/

# View in browser (HTTP mode)
open http://localhost:8000/docs
```

## 🧪 Testing and Validation

### Integration Test
```bash
# Run comprehensive tests
python test_docker_integration.py

# Build and test
python test_docker_integration.py --build
```

### Manual Verification
```bash
# Health check
docker run --rm blockchain-analyzer:latest /app/healthcheck.sh

# Tool verification
make verify-tools

# Container status
make status
```

## 🔒 Security Features

### Container Security
- Non-root user execution
- Read-only filesystem options
- Capability dropping
- Resource limits

### Network Security
- Localhost-only binding options
- Custom network isolation
- Port access control

### Secrets Management
- Environment file for API keys
- Docker secrets support
- Secure volume mounts

## 🚨 Troubleshooting

### Common Issues
1. **Tool not found**: Run health check and verify build
2. **Permission denied**: Check volume mount permissions
3. **Memory issues**: Increase Docker memory limits
4. **Network errors**: Verify port bindings and firewall

### Debug Commands
```bash
# Container logs
docker-compose logs -f

# Resource usage
docker stats

# Shell access
make run-shell

# Clean restart
make clean && make setup
```

## 📈 Performance Optimization

### Resource Allocation
- **Memory**: 4-8GB recommended
- **CPU**: 2+ cores for parallel analysis
- **Storage**: 10GB+ for analysis results

### Tool Configuration
- Adjust timeouts based on contract complexity
- Use appropriate analysis modes (quick/standard/deep)
- Configure parallel workers for Echidna

### Caching
- Docker layer caching for builds
- Volume persistence for results
- Image reuse across environments

## 🚀 Production Deployment

### Docker Compose Production
```bash
# Production deployment
docker-compose -f docker-compose.prod.yml up -d

# Scale services
docker-compose scale blockchain-analyzer-http=3
```

### Orchestration Options
- **Docker Swarm** - Built-in orchestration
- **Kubernetes** - Advanced container orchestration
- **Docker Compose** - Simple multi-container deployment

### Monitoring
- Health check endpoints
- Container metrics collection
- Log aggregation and rotation

## 📚 Additional Resources

### Documentation
- `docs/DOCKER_GUIDE.md` - Comprehensive Docker guide
- `README.md` - Main application documentation
- `setup.sh --help` - Setup script options

### Sample Contracts
- `contracts/VulnerableContract.sol` - Test vulnerabilities
- `contracts/SecureContract.sol` - Secure patterns and Echidna tests

### Development Tools
- `Makefile` - Common operations
- `test_docker_integration.py` - Integration testing
- `.env.example` - Configuration template

## 🎉 Success Verification

After successful setup, you should be able to:

1. ✅ Build Docker image without errors
2. ✅ Start all service modes (MCP, HTTP, Agent, Debug)  
3. ✅ Run security tools (Mythril, Slither, Echidna)
4. ✅ Analyze sample contracts
5. ✅ Access HTTP API documentation
6. ✅ Execute AI agent analysis (with API key)
7. ✅ Mount volumes and persist results

## 🤝 Next Steps

1. **Configure API Keys**: Add Google Gemini API key for AI features
2. **Add Contracts**: Place your Solidity files in `contracts/`
3. **Run Analysis**: Use your preferred service mode
4. **Review Results**: Check `results/` directory for outputs
5. **Integrate**: Connect with your development workflow

The Dockerized application provides a complete, isolated environment for blockchain vulnerability analysis with all necessary tools pre-configured and ready to use.
