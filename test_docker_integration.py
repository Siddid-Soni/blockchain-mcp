#!/usr/bin/env python3
"""
Docker Integration Test for Blockchain Vulnerability Analyzer
Tests all components work correctly in Docker environment
"""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path


class DockerIntegrationTest:
    def __init__(self):
        self.test_results = []
        self.docker_image = "blockchain-analyzer:latest"
        
    def log_result(self, test_name: str, success: bool, message: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message
        })
        print(f"{status} {test_name}: {message}")
    
    def run_docker_command(self, cmd: list, timeout: int = 30) -> tuple[bool, str, str]:
        """Run a docker command and return success, stdout, stderr"""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", "Command timed out"
        except Exception as e:
            return False, "", str(e)
    
    def test_docker_availability(self):
        """Test if Docker is available"""
        success, stdout, stderr = self.run_docker_command(["docker", "--version"])
        self.log_result(
            "Docker Availability",
            success,
            f"Docker version: {stdout.strip()}" if success else f"Error: {stderr}"
        )
        return success
    
    def test_image_exists(self):
        """Test if the blockchain analyzer image exists"""
        success, stdout, stderr = self.run_docker_command(
            ["docker", "images", "-q", self.docker_image]
        )
        image_exists = success and stdout.strip() != ""
        self.log_result(
            "Image Exists",
            image_exists,
            f"Image {self.docker_image} found" if image_exists else "Image not found, please run: docker build -t blockchain-analyzer:latest ."
        )
        return image_exists
    
    def test_container_health_check(self):
        """Test the container health check script"""
        success, stdout, stderr = self.run_docker_command([
            "docker", "run", "--rm", self.docker_image, "/app/healthcheck.sh"
        ], timeout=60)
        
        # Check if key tools are mentioned in output
        tools_found = []
        if stdout:
            if "Mythril" in stdout:
                tools_found.append("Mythril")
            if "Slither" in stdout:
                tools_found.append("Slither")
            if "Echidna" in stdout:
                tools_found.append("Echidna")
            if "Solc" in stdout:
                tools_found.append("Solc")
        
        self.log_result(
            "Health Check",
            success,
            f"Tools found: {', '.join(tools_found)}" if tools_found else f"Error: {stderr}"
        )
        return success
    
    def test_mythril_analysis(self):
        """Test Mythril analysis functionality"""
        contract_code = '''pragma solidity ^0.8.19;
contract Test {
    function vulnerable() public {
        assert(false);
    }
}'''
        
        # Create a temporary contract file
        contract_file = Path("/tmp/test_mythril.sol")
        contract_file.write_text(contract_code)
        
        try:
            success, stdout, stderr = self.run_docker_command([
                "docker", "run", "--rm",
                "-v", f"{contract_file}:/app/test.sol",
                self.docker_image,
                "myth", "analyze", "/app/test.sol", "--execution-timeout", "30"
            ], timeout=60)
            
            # Mythril might return non-zero exit code even on successful analysis
            analysis_ran = "analysis" in stdout.lower() or "issue" in stdout.lower() or len(stdout) > 50
            
            self.log_result(
                "Mythril Analysis",
                analysis_ran,
                "Analysis completed" if analysis_ran else f"Error: {stderr}"
            )
            return analysis_ran
        finally:
            if contract_file.exists():
                contract_file.unlink()
    
    def test_slither_analysis(self):
        """Test Slither analysis functionality"""
        contract_code = '''pragma solidity ^0.8.19;
contract Test {
    uint public value;
    function setValue(uint _value) public {
        value = _value;
    }
}'''
        
        contract_file = Path("/tmp/test_slither.sol")
        contract_file.write_text(contract_code)
        
        try:
            success, stdout, stderr = self.run_docker_command([
                "docker", "run", "--rm",
                "-v", f"{contract_file}:/app/test.sol",
                self.docker_image,
                "slither", "/app/test.sol"
            ], timeout=60)
            
            # Slither might return non-zero for detected issues
            analysis_ran = "test.sol" in stdout or "analyzed" in stdout.lower() or len(stdout) > 20
            
            self.log_result(
                "Slither Analysis",
                analysis_ran,
                "Analysis completed" if analysis_ran else f"Error: {stderr}"
            )
            return analysis_ran
        finally:
            if contract_file.exists():
                contract_file.unlink()
    
    def test_echidna_analysis(self):
        """Test Echidna analysis functionality"""
        contract_code = '''pragma solidity ^0.8.19;
contract Test {
    uint public value;
    
    function setValue(uint _value) public {
        value = _value;
    }
    
    function echidna_value_reasonable() public view returns (bool) {
        return value < 1000000;
    }
}'''
        
        contract_file = Path("/tmp/test_echidna.sol")
        contract_file.write_text(contract_code)
        
        try:
            success, stdout, stderr = self.run_docker_command([
                "docker", "run", "--rm",
                "-v", f"{contract_file}:/app/test.sol",
                self.docker_image,
                "echidna", "/app/test.sol", "--timeout", "10"
            ], timeout=30)
            
            # Echidna success is indicated by completion, not exit code
            analysis_ran = "echidna" in stdout.lower() or "test" in stdout.lower() or len(stdout) > 20
            
            self.log_result(
                "Echidna Analysis",
                analysis_ran,
                "Analysis completed" if analysis_ran else f"Error: {stderr}"
            )
            return analysis_ran
        finally:
            if contract_file.exists():
                contract_file.unlink()
    
    def test_mcp_server_startup(self):
        """Test MCP server can start"""
        # Start container in background and check if it starts successfully
        start_cmd = [
            "docker", "run", "-d", "--name", "test-mcp-server",
            self.docker_image, "mcp"
        ]
        
        success, container_id, stderr = self.run_docker_command(start_cmd)
        
        if success and container_id.strip():
            # Wait a moment for startup
            time.sleep(2)
            
            # Check if container is still running
            check_cmd = ["docker", "ps", "-q", "--filter", f"id={container_id.strip()}"]
            still_running, stdout, _ = self.run_docker_command(check_cmd)
            
            # Clean up
            subprocess.run(["docker", "rm", "-f", "test-mcp-server"], 
                         capture_output=True)
            
            self.log_result(
                "MCP Server Startup",
                still_running and stdout.strip() != "",
                "Server started successfully" if still_running else "Server failed to start or crashed"
            )
            return still_running
        else:
            self.log_result(
                "MCP Server Startup",
                False,
                f"Failed to start container: {stderr}"
            )
            return False
    
    def test_python_environment(self):
        """Test Python environment and package imports"""
        success, stdout, stderr = self.run_docker_command([
            "docker", "run", "--rm", self.docker_image,
            "python", "-c", 
            "import src.blockchain_vuln_analyzer; "
            "from src.blockchain_vuln_analyzer.tools import ToolManager; "
            "print('✓ All imports successful')"
        ], timeout=30)
        
        self.log_result(
            "Python Environment",
            success and "✓ All imports successful" in stdout,
            "Environment setup correctly" if success else f"Import error: {stderr}"
        )
        return success
    
    def test_volumes_and_permissions(self):
        """Test volume mounts and file permissions"""
        # Create test directories if they don't exist
        test_dirs = ["results", "contracts", "temp"]
        for dir_name in test_dirs:
            Path(dir_name).mkdir(exist_ok=True)
        
        # Test writing to mounted volumes
        success, stdout, stderr = self.run_docker_command([
            "docker", "run", "--rm",
            "-v", f"{Path.cwd()}/results:/app/results",
            "-v", f"{Path.cwd()}/contracts:/app/contracts",
            "-v", f"{Path.cwd()}/temp:/app/temp",
            self.docker_image,
            "bash", "-c",
            "echo 'test' > /app/results/test.txt && "
            "echo 'test' > /app/temp/test.txt && "
            "ls -la /app/results /app/temp /app/contracts"
        ])
        
        # Check if test files were created
        test_file_exists = Path("results/test.txt").exists()
        if test_file_exists:
            Path("results/test.txt").unlink()  # Clean up
        
        temp_file_exists = Path("temp/test.txt").exists()
        if temp_file_exists:
            Path("temp/test.txt").unlink()  # Clean up
        
        volumes_work = success and test_file_exists and temp_file_exists
        
        self.log_result(
            "Volume Permissions",
            volumes_work,
            "Volume mounts working correctly" if volumes_work else f"Volume mount issues: {stderr}"
        )
        return volumes_work
    
    def print_summary(self):
        """Print test summary"""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        
        print("\n" + "="*60)
        print("DOCKER INTEGRATION TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {total_tests - passed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if passed_tests < total_tests:
            print("\nFailed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  ❌ {result['test']}: {result['message']}")
        
        print("\n" + "="*60)
        
        return passed_tests == total_tests

    def run_all_tests(self):
        """Run all integration tests"""
        print("🧪 Starting Docker Integration Tests for Blockchain Vulnerability Analyzer\n")
        
        # Basic environment tests
        if not self.test_docker_availability():
            print("❌ Docker not available. Cannot proceed with tests.")
            return False
        
        if not self.test_image_exists():
            print("❌ Docker image not found. Please build the image first:")
            print("   docker build -t blockchain-analyzer:latest .")
            return False
        
        # Core functionality tests
        self.test_container_health_check()
        self.test_python_environment()
        self.test_volumes_and_permissions()
        
        # Security tool tests
        self.test_mythril_analysis()
        self.test_slither_analysis()
        self.test_echidna_analysis()
        
        # Application tests
        self.test_mcp_server_startup()
        
        # Print summary
        return self.print_summary()


def main():
    """Main test execution"""
    tester = DockerIntegrationTest()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--build":
        print("🔨 Building Docker image first...")
        result = subprocess.run([
            "docker", "build", "-t", "blockchain-analyzer:latest", "."
        ])
        if result.returncode != 0:
            print("❌ Failed to build Docker image")
            return 1
        print("✅ Docker image built successfully\n")
    
    success = tester.run_all_tests()
    
    if success:
        print("🎉 All tests passed! Docker environment is ready.")
        return 0
    else:
        print("💥 Some tests failed. Please check the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
