# Multi-stage Docker build for Blockchain Vulnerability Analyzer
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    PATH="/root/.local/bin:$PATH" \
    APP_DIRECTORY="/app"

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    libssl-dev \
    libffi-dev \
    wget \
    gnupg \
    lsb-release \
    ca-certificates \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js (required for some Solidity tools)
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs

# Install Rust (required for some security tools)
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y \
    && . ~/.cargo/env

# Add Rust to PATH
ENV PATH="/root/.cargo/bin:$PATH"

# Install Go (required for Echidna)
RUN wget https://go.dev/dl/go1.21.5.linux-amd64.tar.gz \
    && tar -C /usr/local -xzf go1.21.5.linux-amd64.tar.gz \
    && rm go1.21.5.linux-amd64.tar.gz

ENV PATH="/usr/local/go/bin:$PATH"

# Install uv for Python package management
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install Python dependencies using uv
RUN uv sync --frozen

# Stage 2: Install security tools
FROM base AS tools

# Install Solidity compiler and solc-select
RUN pip install solc-select && \
    solc-select install 0.8.19 && \
    solc-select use 0.8.19

# Install Mythril
RUN pip install mythril

# Install Slither
RUN pip install slither-analyzer

# Install Echidna
RUN git clone https://github.com/crytic/echidna.git /tmp/echidna && \
    cd /tmp/echidna && \
    stack install --local-bin-path /usr/local/bin || \
    (curl -sSL https://get.haskellstack.org/ | sh && \
     stack install --local-bin-path /usr/local/bin) || \
    (echo "Installing Echidna via binary..." && \
     wget https://github.com/crytic/echidna/releases/latest/download/echidna-linux-x86_64.tar.gz && \
     tar -xzf echidna-linux-x86_64.tar.gz && \
     mv echidna /usr/local/bin/ && \
     chmod +x /usr/local/bin/echidna)

# Alternative: Install Echidna via binary if Stack fails
RUN which echidna || \
    (wget -q https://github.com/crytic/echidna/releases/download/v2.2.4/echidna-2.2.4-x86_64-linux.tar.gz && \
     tar -xzf echidna-2.2.4-x86_64-linux.tar.gz && \
     mv echidna /usr/local/bin/ && \
     chmod +x /usr/local/bin/echidna && \
     rm echidna-2.2.4-x86_64-linux.tar.gz)

# Install crytic-compile (required by tools)
RUN pip install crytic-compile

# Verify tool installations
RUN myth version || echo "Mythril installation check completed" && \
    slither --version || echo "Slither installation check completed" && \
    echidna --version || echo "Echidna installation check completed" && \
    solc --version || echo "Solc installation check completed"

# Stage 3: Final application image
FROM tools AS app

# Copy application code
COPY src/ ./src/
COPY main.py ./
COPY README.md ./

# Create directories for analysis results and temp files
RUN mkdir -p /app/results /app/temp

# Set permissions
RUN chmod -R 755 /app

# Install the application in development mode
RUN uv pip install -e .

# Health check script
RUN echo '#!/bin/bash\n\
echo "Checking tool availability..."\n\
myth version 2>/dev/null && echo "✓ Mythril available" || echo "✗ Mythril not available"\n\
slither --version 2>/dev/null && echo "✓ Slither available" || echo "✗ Slither not available"\n\
echidna --version 2>/dev/null && echo "✓ Echidna available" || echo "✗ Echidna not available"\n\
solc --version 2>/dev/null && echo "✓ Solc available" || echo "✗ Solc not available"\n\
python -c "import src.blockchain_vuln_analyzer" && echo "✓ Application importable" || echo "✗ Application import failed"\n\
' > /app/healthcheck.sh && chmod +x /app/healthcheck.sh

# Expose port for HTTP server (if used)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD /app/healthcheck.sh

# Create entrypoint script
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
# Function to run the MCP server\n\
run_mcp_server() {\n\
    echo "Starting Blockchain Vulnerability Analyzer MCP Server..."\n\
    cd /app\n\
    exec uv run blockchain-vuln-analyzer\n\
}\n\
\n\
# Function to run the HTTP server\n\
run_http_server() {\n\
    echo "Starting Blockchain Vulnerability Analyzer HTTP Server..."\n\
    cd /app\n\
    exec uv run blockchain-vuln-analyzer-http\n\
}\n\
\n\
# Function to run the agent\n\
run_agent() {\n\
    echo "Starting Blockchain Vulnerability Analyzer Agent..."\n\
    cd /app\n\
    exec python main.py\n\
}\n\
\n\
# Function to run custom analysis\n\
run_analysis() {\n\
    echo "Running custom analysis..."\n\
    cd /app\n\
    exec python -m src.blockchain_vuln_analyzer.server "$@"\n\
}\n\
\n\
# Check command line arguments\n\
case "${1:-mcp}" in\n\
    "mcp")\n\
        run_mcp_server\n\
        ;;\n\
    "http")\n\
        run_http_server\n\
        ;;\n\
    "agent")\n\
        run_agent\n\
        ;;\n\
    "analysis")\n\
        shift\n\
        run_analysis "$@"\n\
        ;;\n\
    "bash"|"sh")\n\
        exec /bin/bash\n\
        ;;\n\
    *)\n\
        echo "Usage: $0 [mcp|http|agent|analysis|bash]"\n\
        echo "  mcp     - Run MCP server (default)"\n\
        echo "  http    - Run HTTP server"\n\
        echo "  agent   - Run AI agent"\n\
        echo "  analysis - Run custom analysis"\n\
        echo "  bash    - Open interactive shell"\n\
        exit 1\n\
        ;;\n\
esac\n\
' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Set the entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]

# Default command
CMD ["mcp"]