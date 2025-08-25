#!/usr/bin/env python3
"""
Manual Contract Analysis Demo - Shows what our tools would detect
"""

import re
from pathlib import Path

def analyze_vulnerable_contract():
    """Analyze the VulnerableContract.sol for known vulnerabilities"""
    
    print("🔍 BLOCKCHAIN VULNERABILITY ANALYZER - MANUAL DEMO")
    print("=" * 60)
    print()
    
    # Read the contract
    contract_path = Path("contracts/VulnerableContract.sol")
    if not contract_path.exists():
        print("❌ Contract file not found")
        return
    
    with open(contract_path, 'r') as f:
        contract_code = f.read()
    
    vulnerabilities_found = []
    
    print("📋 ANALYZING: VulnerableContract.sol")
    print("-" * 40)
    
    # 1. Reentrancy Detection
    if re.search(r'\.call\{value:', contract_code) and re.search(r'balances\[.*\]\s*-=', contract_code):
        vulnerabilities_found.append({
            'type': 'Reentrancy Attack',
            'severity': 'HIGH',
            'line': 'withdraw() function',
            'description': 'External call before state change allows reentrancy attacks'
        })
    
    # 2. tx.origin usage
    if 'tx.origin' in contract_code:
        vulnerabilities_found.append({
            'type': 'tx.origin Usage',
            'severity': 'MEDIUM',
            'line': 'onlyOwnerTxOrigin() function', 
            'description': 'Using tx.origin for authentication is vulnerable to phishing'
        })
    
    # 3. Unchecked external calls
    if re.search(r'\.call\{.*\}\(\"\"\);', contract_code) and not re.search(r'require\(.*\.call', contract_code):
        vulnerabilities_found.append({
            'type': 'Unchecked External Call',
            'severity': 'MEDIUM',
            'line': 'unsafeTransfer() function',
            'description': 'External call return value not checked'
        })
    
    # 4. Selfdestruct usage
    if 'selfdestruct' in contract_code:
        vulnerabilities_found.append({
            'type': 'Suicidal Contract',
            'severity': 'CRITICAL',
            'line': 'onlyOwnerTxOrigin() function',
            'description': 'Contract can be destroyed, leading to fund loss'
        })
    
    # 5. Unbounded loops
    if re.search(r'for\s*\(.*users\.length.*\)', contract_code):
        vulnerabilities_found.append({
            'type': 'Denial of Service',
            'severity': 'MEDIUM', 
            'line': 'distributeToAllUsers() function',
            'description': 'Unbounded loop can cause gas limit issues'
        })
    
    # 6. Weak randomness
    if 'block.timestamp' in contract_code and 'block.difficulty' in contract_code:
        vulnerabilities_found.append({
            'type': 'Weak Randomness',
            'severity': 'LOW',
            'line': 'weakRandom() function',
            'description': 'Using predictable block properties for randomness'
        })
    
    # 7. Missing access control
    if re.search(r'function initialize.*external', contract_code) and 'onlyOwner' not in contract_code.split('function initialize')[1].split('function')[0]:
        vulnerabilities_found.append({
            'type': 'Missing Access Control',
            'severity': 'HIGH',
            'line': 'initialize() function',
            'description': 'Critical function lacks access control'
        })
    
    # 8. Assert misuse
    if re.search(r'assert\(input', contract_code):
        vulnerabilities_found.append({
            'type': 'Assert Misuse',
            'severity': 'LOW',
            'line': 'unsafeAssert() function',
            'description': 'Assert should not be used for input validation'
        })
    
    # Display results
    print(f"🎯 ANALYSIS COMPLETE: {len(vulnerabilities_found)} vulnerabilities found")
    print()
    
    for i, vuln in enumerate(vulnerabilities_found, 1):
        severity_emoji = {
            'CRITICAL': '🔴',
            'HIGH': '🟠', 
            'MEDIUM': '🟡',
            'LOW': '🟢'
        }
        
        print(f"{severity_emoji.get(vuln['severity'], '⚪')} {i}. {vuln['type']} ({vuln['severity']})")
        print(f"   Location: {vuln['line']}")
        print(f"   Issue: {vuln['description']}")
        print()
    
    # Summary by severity
    severity_counts = {}
    for vuln in vulnerabilities_found:
        severity_counts[vuln['severity']] = severity_counts.get(vuln['severity'], 0) + 1
    
    print("📊 SEVERITY SUMMARY:")
    print("-" * 20)
    for severity, count in severity_counts.items():
        print(f"{severity}: {count}")
    
    # Calculate security score
    score_deductions = {
        'CRITICAL': 25,
        'HIGH': 15,
        'MEDIUM': 10, 
        'LOW': 5
    }
    
    total_deduction = sum(score_deductions.get(vuln['severity'], 0) for vuln in vulnerabilities_found)
    security_score = max(0, 100 - total_deduction)
    
    print()
    print(f"🎯 SECURITY SCORE: {security_score}/100")
    
    if security_score >= 80:
        print("✅ GOOD - Minor issues detected")
    elif security_score >= 60:
        print("⚠️  MODERATE - Several security concerns") 
    elif security_score >= 40:
        print("🔶 POOR - Significant security risks")
    else:
        print("🚨 CRITICAL - Major security vulnerabilities")
    
    print()
    print("🛠  WHAT OUR DOCKER TOOLS WOULD DO:")
    print("-" * 35)
    print("🔹 Slither: Static analysis for all vulnerability patterns")
    print("🔹 Mythril: Symbolic execution for reentrancy & overflow detection")
    print("🔹 Echidna: Property-based testing for invariant violations")
    print()
    print("🐳 To run full analysis:")
    print("   docker-compose --profile http up")
    print("   curl -X POST http://localhost:8000/analyze \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{\"contract_file\": \"contracts/VulnerableContract.sol\"}'")

if __name__ == "__main__":
    analyze_vulnerable_contract()
