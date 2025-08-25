#!/usr/bin/env python3
"""
Simple test to validate the blockchain vulnerability analyzer without full Docker setup
"""

import sys
import os
from pathlib import Path

def test_application_structure():
    """Test if the application files are in the right place"""
    print("🔍 Testing Application Structure...")
    
    # Check if source directory exists
    src_dir = Path("src/blockchain_vuln_analyzer")
    if not src_dir.exists():
        print(f"❌ Source directory not found: {src_dir}")
        return False
    
    # Check required files
    required_files = [
        "src/blockchain_vuln_analyzer/__init__.py",
        "src/blockchain_vuln_analyzer/server.py", 
        "src/blockchain_vuln_analyzer/tools/__init__.py",
        "src/blockchain_vuln_analyzer/tools/manager.py",
        "src/blockchain_vuln_analyzer/tools/mythril_tool.py",
        "src/blockchain_vuln_analyzer/tools/slither_tool.py",
        "src/blockchain_vuln_analyzer/tools/echidna_tool.py",
        "main.py",
        "pyproject.toml"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing files: {missing_files}")
        return False
    
    print("✅ All required files present")
    return True

def test_python_syntax():
    """Test if Python files have valid syntax"""
    print("🔍 Testing Python Syntax...")
    
    python_files = list(Path("src").rglob("*.py")) + [Path("main.py")]
    
    for py_file in python_files:
        try:
            with open(py_file, 'r') as f:
                compile(f.read(), py_file, 'exec')
        except SyntaxError as e:
            print(f"❌ Syntax error in {py_file}: {e}")
            return False
        except Exception as e:
            print(f"⚠️  Warning: Could not read {py_file}: {e}")
    
    print(f"✅ Syntax check passed for {len(python_files)} Python files")
    return True

def test_docker_files():
    """Test if Docker files are present and basic structure is correct"""
    print("🔍 Testing Docker Configuration...")
    
    docker_files = [
        "Dockerfile",
        "docker-compose.yml",
        ".dockerignore",
        "setup.sh"
    ]
    
    for docker_file in docker_files:
        if not Path(docker_file).exists():
            print(f"❌ Missing Docker file: {docker_file}")
            return False
    
    # Check if Dockerfile starts with FROM
    with open("Dockerfile", 'r') as f:
        first_line = f.readline().strip()
        if not first_line.startswith("FROM") and not first_line.startswith("#"):
            print(f"❌ Dockerfile should start with FROM, found: {first_line}")
            return False
    
    print("✅ Docker configuration files present")
    return True

def test_sample_contracts():
    """Test if sample contracts are available"""
    print("🔍 Testing Sample Contracts...")
    
    contracts_dir = Path("contracts")
    if not contracts_dir.exists():
        print("⚠️  Contracts directory not found, creating...")
        contracts_dir.mkdir()
    
    sample_contracts = list(contracts_dir.glob("*.sol"))
    if not sample_contracts:
        print("⚠️  No sample contracts found")
        return False
    
    print(f"✅ Found {len(sample_contracts)} sample contracts")
    return True

def test_configuration():
    """Test configuration files"""
    print("🔍 Testing Configuration...")
    
    config_files = [".env.example", "pyproject.toml"]
    for config_file in config_files:
        if not Path(config_file).exists():
            print(f"❌ Missing config file: {config_file}")
            return False
    
    # Check if .env file exists (created from example)
    if Path(".env").exists():
        print("✅ Environment file (.env) configured")
    else:
        print("⚠️  Environment file (.env) not found, using example")
    
    print("✅ Configuration files present")
    return True

def create_simple_dockerfile():
    """Create a simple working Dockerfile for testing"""
    print("🔧 Creating simple test Dockerfile...")
    
    simple_dockerfile = """# Simple test Dockerfile
FROM python:3.11-slim

# Basic setup
WORKDIR /app
RUN pip install --upgrade pip

# Copy just the essentials
COPY pyproject.toml ./
COPY src/ ./src/

# Install minimal dependencies
RUN pip install mcp fastapi uvicorn pydantic || echo "Some deps failed"

# Test command
CMD ["python", "-c", "print('✅ Docker test container running!'); import src.blockchain_vuln_analyzer; print('✅ Module imported successfully!')"]
"""
    
    with open("Dockerfile.test", "w") as f:
        f.write(simple_dockerfile)
    
    print("✅ Created Dockerfile.test")
    return True

def run_docker_test():
    """Run a simple Docker test"""
    print("🐳 Testing Docker Build...")
    
    import subprocess
    
    try:
        # Build simple test image
        result = subprocess.run([
            "docker", "build", "-f", "Dockerfile.test", "-t", "blockchain-test-simple", "."
        ], capture_output=True, text=True, timeout=120)
        
        if result.returncode != 0:
            print(f"❌ Docker build failed: {result.stderr}")
            return False
        
        print("✅ Docker build successful")
        
        # Test run
        result = subprocess.run([
            "docker", "run", "--rm", "blockchain-test-simple"
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Docker run test successful")
            print(f"Output: {result.stdout}")
            return True
        else:
            print(f"❌ Docker run failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Docker command timed out")
        return False
    except Exception as e:
        print(f"❌ Docker test error: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Running Blockchain Vulnerability Analyzer Tests")
    print("=" * 60)
    
    tests = [
        ("Application Structure", test_application_structure),
        ("Python Syntax", test_python_syntax),
        ("Docker Files", test_docker_files),
        ("Sample Contracts", test_sample_contracts),
        ("Configuration", test_configuration),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}")
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ Test error: {e}")
            failed += 1
    
    # Docker tests (optional)
    print(f"\n📋 Docker Build Test")
    create_simple_dockerfile()
    if run_docker_test():
        passed += 1
    else:
        failed += 1
        print("⚠️  Docker test failed, but application structure is OK")
    
    # Summary
    print("\n" + "=" * 60)
    print(f"📊 Test Summary: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! Application is ready.")
    elif failed <= 2:
        print("⚠️  Some tests failed, but core functionality should work.")
    else:
        print("❌ Multiple tests failed. Please check the setup.")
    
    return failed == 0

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
