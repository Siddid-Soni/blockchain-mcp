# Blockchain Vulnerability Analyzer Makefile

.PHONY: help setup build run-mcp run-http run-agent run-shell test clean logs

# Default target
help:
	@echo "Blockchain Vulnerability Analyzer - Docker Commands"
	@echo ""
	@echo "Setup Commands:"
	@echo "  setup     - Complete setup (build image, create dirs, etc.)"
	@echo "  build     - Build Docker image"
	@echo ""
	@echo "Run Commands:"
	@echo "  run-mcp   - Run MCP server"
	@echo "  run-http  - Run HTTP server (http://localhost:8000)"
	@echo "  run-agent - Run AI agent"
	@echo "  run-shell - Open interactive shell"
	@echo ""
	@echo "Management Commands:"
	@echo "  logs      - Show container logs"
	@echo "  test      - Run tests"
	@echo "  clean     - Clean up containers and images"
	@echo "  stop      - Stop all running containers"
	@echo ""
	@echo "Analysis Commands:"
	@echo "  analyze-sample - Analyze sample vulnerable contract"
	@echo "  verify-tools   - Verify all security tools are working"

# Setup commands
setup:
	@echo "Running complete setup..."
	./setup.sh

build:
	@echo "Building Docker image..."
	docker build -t blockchain-analyzer:latest .

# Run commands
run-mcp:
	@echo "Starting MCP server..."
	docker-compose --profile mcp up

run-http:
	@echo "Starting HTTP server on http://localhost:8000..."
	docker-compose --profile http up

run-agent:
	@echo "Starting AI agent..."
	docker-compose --profile agent up

run-shell:
	@echo "Opening interactive shell..."
	docker-compose --profile debug up

# Management commands
logs:
	docker-compose logs -f

stop:
	@echo "Stopping all containers..."
	docker-compose down

test:
	@echo "Running tests..."
	docker run --rm -v $(PWD):/app/workspace blockchain-analyzer:latest python -m pytest /app/workspace/test_comprehensive.py -v

clean:
	@echo "Cleaning up Docker resources..."
	docker-compose down -v
	docker rmi blockchain-analyzer:latest 2>/dev/null || true
	docker system prune -f

# Analysis commands
analyze-sample:
	@echo "Analyzing sample vulnerable contract..."
	docker run --rm -v $(PWD)/contracts:/app/contracts blockchain-analyzer:latest bash -c "\
		echo 'Running Slither analysis...' && \
		slither /app/contracts/VulnerableContract.sol --json - || true && \
		echo -e '\n\nRunning Mythril analysis...' && \
		myth analyze /app/contracts/VulnerableContract.sol --execution-timeout 60 || true"

verify-tools:
	@echo "Verifying security tools..."
	docker run --rm blockchain-analyzer:latest /app/healthcheck.sh

# Development commands
dev-setup:
	@echo "Setting up development environment..."
	cp .env.example .env
	mkdir -p results contracts temp
	@echo "Development environment ready!"
	@echo "Don't forget to update the GOOGLE_API_KEY in .env file"

# Docker management
docker-clean:
	@echo "Cleaning all Docker resources..."
	docker system prune -a -f --volumes

docker-rebuild:
	@echo "Rebuilding Docker image from scratch..."
	docker build --no-cache -t blockchain-analyzer:latest .

# Quick analysis shortcuts
quick-slither:
	docker run --rm -v $(PWD)/contracts:/app/contracts blockchain-analyzer:latest \
		slither /app/contracts/VulnerableContract.sol

quick-mythril:
	docker run --rm -v $(PWD)/contracts:/app/contracts blockchain-analyzer:latest \
		myth analyze /app/contracts/VulnerableContract.sol --execution-timeout 60

quick-echidna:
	docker run --rm -v $(PWD)/contracts:/app/contracts blockchain-analyzer:latest \
		echidna /app/contracts/SecureContract.sol --contract EchidnaTest --timeout 30

# Environment management
check-env:
	@echo "Checking environment configuration..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make dev-setup' first."; \
		exit 1; \
	fi
	@if grep -q "your-api-key-here" .env; then \
		echo "⚠️  Please update GOOGLE_API_KEY in .env file for AI agent functionality"; \
	else \
		echo "✅ Environment configuration looks good"; \
	fi

# Show status
status:
	@echo "Container Status:"
	@docker-compose ps || echo "No containers running"
	@echo ""
	@echo "Image Status:"
	@docker images | grep blockchain-analyzer || echo "Image not built"
	@echo ""
	@echo "Volume Status:"
	@docker volume ls | grep blockchain || echo "No volumes created"
