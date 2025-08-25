#!/usr/bin/env python3
import requests
import json

# Test contract with known vulnerabilities
test_contract = """
pragma solidity ^0.8.13;

contract Vulnerable {
    mapping(address => uint256) public balances;
    
    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }
    
    function withdraw() public {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "No balance");
        
        // Vulnerability: External call before state change (reentrancy)
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        
        balances[msg.sender] = 0; // State change after external call
    }
}
"""

def test_analyze_endpoint():
    url = "http://localhost:8005/analyze"
    payload = {
        "contract_code": test_contract,
        "prompt": "Focus on reentrancy vulnerabilities"
    }
    
    print("Testing /analyze endpoint...")
    print(f"Sending request to: {url}")
    
    try:
        response = requests.post(url, json=payload, timeout=120)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("Response structure:")
            print(f"- success: {data.get('success')}")
            print(f"- model: {data.get('model')}")
            print(f"- security_score: {data.get('security_score')}")
            print(f"- summary: {data.get('summary')}")
            print(f"- vulnerabilities count: {len(data.get('vulnerabilities', []))}")
            
            # Print vulnerabilities
            vulns = data.get('vulnerabilities', [])
            for i, vuln in enumerate(vulns):
                print(f"\nVulnerability {i+1}:")
                print(f"  - ID: {vuln.get('id')}")
                print(f"  - Severity: {vuln.get('severity')}")
                print(f"  - Title: {vuln.get('title')}")
                print(f"  - Line: {vuln.get('line', 'N/A')}")
            
            # Print raw output (first 500 chars)
            raw_output = data.get('output', '')
            print(f"\nRaw output (first 500 chars):")
            print(raw_output[:500] + "..." if len(raw_output) > 500 else raw_output)
            
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_analyze_endpoint()
