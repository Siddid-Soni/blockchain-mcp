// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title SecureContract
 * @dev This contract demonstrates secure coding practices
 */
contract SecureContract {
    mapping(address => uint256) private balances;
    address public owner;
    uint256 public totalSupply;
    bool private nonReentrant;
    
    event Deposit(address indexed user, uint256 amount);
    event Withdrawal(address indexed user, uint256 amount);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    
    constructor() {
        owner = msg.sender;
        totalSupply = 1000000 ether;
        balances[msg.sender] = totalSupply;
    }
    
    // Reentrancy guard
    modifier noReentrant() {
        require(!nonReentrant, "ReentrancyGuard: reentrant call");
        nonReentrant = true;
        _;
        nonReentrant = false;
    }
    
    // Access control
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    // Input validation
    modifier validAddress(address _address) {
        require(_address != address(0), "Invalid address");
        _;
    }
    
    // Secure withdrawal with reentrancy protection
    function withdraw(uint256 amount) external noReentrant {
        require(amount > 0, "Amount must be positive");
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        // State change before external call (CEI pattern)
        balances[msg.sender] -= amount;
        
        // External call last
        (bool success,) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        
        emit Withdrawal(msg.sender, amount);
    }
    
    // Secure deposit function
    function deposit() external payable {
        require(msg.value > 0, "Must send positive amount");
        
        balances[msg.sender] += msg.value;
        emit Deposit(msg.sender, msg.value);
    }
    
    // Secure transfer with proper checks
    function transfer(address to, uint256 amount) external validAddress(to) {
        require(amount > 0, "Amount must be positive");
        require(balances[msg.sender] >= amount, "Insufficient balance");
        require(to != msg.sender, "Cannot transfer to self");
        
        balances[msg.sender] -= amount;
        balances[to] += amount;
    }
    
    // Secure ownership transfer
    function transferOwnership(address newOwner) external onlyOwner validAddress(newOwner) {
        address previousOwner = owner;
        owner = newOwner;
        emit OwnershipTransferred(previousOwner, newOwner);
    }
    
    // View functions
    function getBalance(address user) external view returns (uint256) {
        return balances[user];
    }
    
    function getContractBalance() external view returns (uint256) {
        return address(this).balance;
    }
    
    // Emergency functions with proper access control
    function emergencyWithdraw() external onlyOwner {
        uint256 contractBalance = address(this).balance;
        require(contractBalance > 0, "No funds to withdraw");
        
        (bool success,) = owner.call{value: contractBalance}("");
        require(success, "Emergency withdrawal failed");
    }
    
    // Proper random number generation (using external oracle would be better)
    function generateSecureRandom(uint256 seed) external view returns (uint256) {
        // Note: This is still not truly random, but better than block properties
        return uint256(keccak256(abi.encodePacked(
            blockhash(block.number - 1),
            msg.sender,
            seed
        )));
    }
    
    // Batch operations with gas limit protection
    function batchTransfer(address[] calldata recipients, uint256[] calldata amounts) external {
        require(recipients.length == amounts.length, "Arrays length mismatch");
        require(recipients.length <= 100, "Too many recipients"); // Gas limit protection
        
        uint256 totalAmount = 0;
        
        // Calculate total first
        for (uint256 i = 0; i < amounts.length; i++) {
            require(amounts[i] > 0, "Amount must be positive");
            require(recipients[i] != address(0), "Invalid recipient");
            totalAmount += amounts[i];
        }
        
        require(balances[msg.sender] >= totalAmount, "Insufficient balance");
        
        // Execute transfers
        balances[msg.sender] -= totalAmount;
        for (uint256 i = 0; i < recipients.length; i++) {
            balances[recipients[i]] += amounts[i];
        }
    }
    
    // Secure assertion usage
    function secureValidation(uint256 input) external pure returns (uint256) {
        require(input > 0, "Input must be positive"); // Use require for validation
        
        uint256 result = input * 2;
        assert(result >= input); // Assert for invariants that should never fail
        
        return result;
    }
}

/**
 * @title EchidnaTest
 * @dev Contract with properties for Echidna testing
 */
contract EchidnaTest is SecureContract {
    
    // Echidna property: Total supply should remain constant
    function echidna_total_supply_constant() public view returns (bool) {
        return totalSupply == 1000000 ether;
    }
    
    // Echidna property: Contract balance should never exceed total supply
    function echidna_balance_never_exceeds_supply() public view returns (bool) {
        return address(this).balance <= totalSupply;
    }
    
    // Echidna property: Owner should always be valid
    function echidna_owner_valid() public view returns (bool) {
        return owner != address(0);
    }
    
    // Echidna property: User balance should never exceed total supply
    function echidna_user_balance_reasonable(address user) public view returns (bool) {
        return balances[user] <= totalSupply;
    }
}
