// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title VulnerableContract
 * @dev This contract contains multiple vulnerabilities for testing purposes
 * DO NOT USE IN PRODUCTION
 */
contract VulnerableContract {
    mapping(address => uint256) public balances;
    address public owner;
    uint256 public totalSupply;
    bool private locked;
    
    event Deposit(address indexed user, uint256 amount);
    event Withdrawal(address indexed user, uint256 amount);
    
    constructor() {
        owner = msg.sender;
        totalSupply = 1000000 ether;
        balances[msg.sender] = totalSupply;
    }
    
    // Vulnerability 1: Reentrancy attack
    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        // External call before state change - vulnerable to reentrancy
        (bool success,) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        
        balances[msg.sender] -= amount; // State change after external call
        
        emit Withdrawal(msg.sender, amount);
    }
    
    // Vulnerability 2: Integer overflow (in older Solidity versions)
    function unsafeAdd(uint256 a, uint256 b) public pure returns (uint256) {
        // This would overflow in Solidity < 0.8.0 without SafeMath
        return a + b;
    }
    
    // Vulnerability 3: tx.origin usage for authentication
    function onlyOwnerTxOrigin() external {
        require(tx.origin == owner, "Not owner"); // Should use msg.sender
        // Dangerous operation
        selfdestruct(payable(owner));
    }
    
    // Vulnerability 4: Unchecked external call
    function unsafeTransfer(address to, uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        balances[msg.sender] -= amount;
        balances[to] += amount;
        
        // Unchecked external call
        to.call{value: amount}("");
    }
    
    // Vulnerability 5: Denial of Service via unbounded loop
    address[] public users;
    
    function addUser(address user) external {
        users.push(user);
    }
    
    function distributeToAllUsers(uint256 amount) external {
        // Unbounded loop - can cause DoS if too many users
        for (uint256 i = 0; i < users.length; i++) {
            balances[users[i]] += amount;
        }
    }
    
    // Vulnerability 6: Weak randomness
    function weakRandom() public view returns (uint256) {
        // Predictable randomness using block properties
        return uint256(keccak256(abi.encodePacked(block.timestamp, block.difficulty, msg.sender)));
    }
    
    // Vulnerability 7: Unprotected initialization
    function initialize(address _owner) external {
        // No access control - anyone can call this
        owner = _owner;
    }
    
    // Vulnerability 8: Frozen Ether
    function deposit() external payable {
        balances[msg.sender] += msg.value;
        emit Deposit(msg.sender, msg.value);
    }
    
    // No way to withdraw Ether sent to contract - funds are frozen
    
    // Vulnerability 9: Assert usage instead of require
    function unsafeAssert(uint256 input) external pure {
        assert(input > 0); // Should use require for input validation
    }
    
    // Vulnerability 10: Timestamp dependence
    function timestampDependentFunction() external view returns (bool) {
        // Miners can manipulate timestamp within 15 seconds
        return block.timestamp % 2 == 0;
    }
    
    // Some functions that should pass basic checks
    function safeTransfer(address to, uint256 amount) external {
        require(msg.sender == owner, "Only owner");
        require(to != address(0), "Invalid address");
        require(amount > 0, "Amount must be positive");
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        balances[msg.sender] -= amount;
        balances[to] += amount;
    }
    
    function getBalance(address user) external view returns (uint256) {
        return balances[user];
    }
    
    // Modifier for access control
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    function changeOwner(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid new owner");
        owner = newOwner;
    }
}
