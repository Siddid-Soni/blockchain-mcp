// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract SimpleTest {
    mapping(address => uint256) public balances;
    
    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) public {
        require(balances[msg.sender] >= amount, "Insufficient balance");

        // 👇 Send Ether BEFORE updating state — THIS is the vulnerability
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");

        balances[msg.sender] -= amount; // 👈 too late — attacker can reenter before this
    }
}
