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
