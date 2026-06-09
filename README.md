# Bitcoin Explorer in Python (RPC Edition)

A simple CLI tool to explore the Bitcoin blockchain by communicating directly with a **Bitcoin Core** node using JSON-RPC.

## Features (Day 2 Challenges)
- **CHALLENGE 1: Show Blockchain Info**: Connects to the node and retrieves `getblockchaininfo`.
- **CHALLENGE 2: Check Wallet Balance**: Uses `getbalance` to show the current wallet total.
- **CHALLENGE 3: List Recent Transactions**: Uses `listtransactions` to display the last 10 activities.
- **CHALLENGE 4: Decode a Transaction**: Uses `getrawtransaction` to inspect inputs (handling coinbase) and outputs.
- **CHALLENGE 5: Display Block Details**: Uses `getblock` and `getblockhash` to explore blocks by height or hash.

## How to Run
1. Ensure your Bitcoin Core node is running (e.g., in `regtest` mode).
2. Install the required libraries:
   ```bash
   pip install requests rich
   ```
3. Run the script:
   ```bash
   python3 explorer.py
   ```

## Technical Walkthrough
- **JSON-RPC**: Instead of a standard web API, we send structured JSON requests to port `18443`.
- **Authentication**: The script uses the `rpcuser` and `rpcpassword` defined in your `bitcoin.conf`.
- **Coinbase Detection**: In Challenge 4, the script checks for the `coinbase` key in transaction inputs to identify mining rewards.
