import requests
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
import sys

console = Console()

# RPC Configuration
RPC_USER = "bootcamp"
RPC_PASS = "bootcamp123"
RPC_BASE_URL = "http://127.0.0.1:18443"
CURRENT_WALLET = None

def sat_to_btc(sats):
    """Convert satoshis to Bitcoin."""
    return sats / 100_000_000

def call_rpc(method, params=[], use_wallet=True, quiet=False):
    """Helper function to send JSON-RPC commands."""
    url = RPC_BASE_URL
    if use_wallet and CURRENT_WALLET:
        url = f"{RPC_BASE_URL}/wallet/{CURRENT_WALLET}"
    payload = {"jsonrpc": "2.0", "id": "explorer", "method": method, "params": params}
    try:
        response = requests.post(url, auth=(RPC_USER, RPC_PASS), data=json.dumps(payload), headers={"content-type": "application/json"}, timeout=10)
        response.raise_for_status()
        result = response.json()
        if result.get("error"):
            return None
        return result.get("result")
    except Exception:
        return None

def select_wallet():
    global CURRENT_WALLET
    wallets = call_rpc("listwallets", [], use_wallet=False)
    if not wallets: return
    CURRENT_WALLET = wallets[0]

def show_blockchain_info():
    info = call_rpc("getblockchaininfo", use_wallet=False)
    if info: print(info)

def check_wallet_balance():
    balance = call_rpc("getbalance")
    if balance is not None: print(balance)

def list_recent_transactions():
    txs = call_rpc("listtransactions", ["*", 10])
