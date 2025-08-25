#!/bin/bash

# Blockchain Vulnerability Analyzer - Docker Setup Script

set -e

echo "🚀 Setting up Blockchain Vulnerability Analyzer Docker Environment"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}[SETUP]${NC} $1"
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    print_status "Docker is installed"
}

# Check if Docker Compose is installed
check_docker_compose() {
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    print_status "Docker Compose is installed"
}

# Create necessary directories
create_directories() {
    print_header "Creating necessary directories..."
    
    mkdir -p results
    mkdir -p contracts
    mkdir -p temp
    
    print_status "Directories created"
}

# Create environment file
create_env_file() {
    print_header "Setting up environment file..."
    
    if [ ! -f .env ]; then
        cat > .env << EOF
# Google Gemini API Key (required for AI agent mode)
GOOGLE_API_KEY=your-api-key-here

# Application settings
PYTHONUNBUFFERED=1
LOG_LEVEL=INFO

# Tool settings
MYTHRIL_TIMEOUT=300
SLITHER_TIMEOUT=120
ECHIDNA_TIMEOUT=60
ECHIDNA_TEST_LIMIT=50000
ECHIDNA_SEQ_LEN=100

# Server settings
HTTP_HOST=0.0.0.0
HTTP_PORT=8000
EOF
        print_status "Environment file created at .env"
        print_warning "Please update the GOOGLE_API_KEY in .env file for AI agent functionality"
    else
        print_status "Environment file already exists"
    fi
}

# Build Docker image
build_image() {
    print_header "Building Docker image..."
    
    docker build -t blockchain-analyzer:latest .
    
    if [ $? -eq 0 ]; then
        print_status "Docker image built successfully"
    else
        print_error "Failed to build Docker image"
        exit 1
    fi
}

# Verify tools in container
verify_tools() {
    print_header "Verifying security tools in container..."
    
    docker run --rm blockchain-analyzer:latest /app/healthcheck.sh
    
    if [ $? -eq 0 ]; then
        print_status "All tools verified successfully"
    else
        print_warning "Some tools may not be available, but the container should still work"
    fi
}

# Display usage information
show_usage() {
    print_header "Setup completed! Here's how to use the application:"
    
    echo ""
    echo -e "${GREEN}Available modes:${NC}"
    echo ""
    echo -e "${BLUE}1. MCP Server Mode:${NC}"
    echo "   docker-compose --profile mcp up"
    echo "   # Runs as an MCP (Model Context Protocol) server"
    echo ""
    echo -e "${BLUE}2. HTTP Server Mode:${NC}"
    echo "   docker-compose --profile http up"
    echo "   # Runs HTTP server on http://localhost:8000"
    echo ""
    echo -e "${BLUE}3. AI Agent Mode:${NC}"
    echo "   docker-compose --profile agent up"
    echo "   # Runs AI agent (requires GOOGLE_API_KEY in .env)"
    echo ""
    echo -e "${BLUE}4. Interactive Shell:${NC}"
    echo "   docker-compose --profile debug up"
    echo "   # Opens interactive shell for debugging"
    echo ""
    echo -e "${GREEN}Direct Docker commands:${NC}"
    echo ""
    echo "   # Run MCP server"
    echo "   docker run -it --rm blockchain-analyzer:latest mcp"
    echo ""
    echo "   # Run HTTP server"
    echo "   docker run -it --rm -p 8000:8000 blockchain-analyzer:latest http"
    echo ""
    echo "   # Run AI agent"
    echo "   docker run -it --rm -e GOOGLE_API_KEY=your-key blockchain-analyzer:latest agent"
    echo ""
    echo "   # Interactive shell"
    echo "   docker run -it --rm blockchain-analyzer:latest bash"
    echo ""
    echo -e "${GREEN}Example contract analysis:${NC}"
    echo ""
    echo "   # Place your .sol files in the ./contracts directory"
    echo "   # They will be available in the container at /app/contracts"
    echo ""
    echo -e "${YELLOW}Note:${NC} Results will be saved in the ./results directory"
}

# Main execution
main() {
    print_header "Starting setup process..."
    
    check_docker
    check_docker_compose
    create_directories
    create_env_file
    build_image
    verify_tools
    show_usage
    
    echo ""
    print_status "Setup completed successfully! 🎉"
}

# Handle script arguments
case "${1:-setup}" in
    "setup")
        main
        ;;
    "build")
        build_image
        ;;
    "verify")
        verify_tools
        ;;
    "clean")
        print_header "Cleaning up Docker resources..."
        docker-compose down -v
        docker rmi blockchain-analyzer:latest 2>/dev/null || true
        docker system prune -f
        print_status "Cleanup completed"
        ;;
    "help")
        echo "Usage: $0 [setup|build|verify|clean|help]"
        echo "  setup  - Complete setup (default)"
        echo "  build  - Build Docker image only"
        echo "  verify - Verify tools in container"
        echo "  clean  - Clean up Docker resources"
        echo "  help   - Show this help"
        ;;
    *)
        print_error "Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac
