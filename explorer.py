import requests
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
import sys

# Initialize Rich console for pretty output
console = Console()

# RPC Configuration from bitcoin.conf
RPC_USER = "bootcamp"
RPC_PASS = "bootcamp123"
RPC_BASE_URL = "http://127.0.0.1:18443"
CURRENT_WALLET = None

def call_rpc(method, params=[], use_wallet=True, quiet=False):
    """Helper function to send JSON-RPC commands to Bitcoin Core."""
    url = RPC_BASE_URL
    if use_wallet and CURRENT_WALLET:
        url = f"{RPC_BASE_URL}/wallet/{CURRENT_WALLET}"

    payload = {
        "jsonrpc": "2.0",
        "id": "python-explorer",
        "method": method,
        "params": params,
    }
    try:
        response = requests.post(
            url,
            auth=(RPC_USER, RPC_PASS),
            data=json.dumps(payload),
            headers={'content-type': 'application/json'},
            timeout=10
        )
        response.raise_for_status()
        result = response.json()
        if result.get('error'):
            if not quiet:
                # If we get a wallet error, it might be because no wallet is selected
                if not CURRENT_WALLET and use_wallet:
                    console.print("[yellow]Hint: No wallet selected. Use option [6] to select a wallet.[/yellow]")
                console.print(f"[bold red]RPC Error:[/bold red] {result['error']}")
            return None
        return result.get('result')
    except requests.exceptions.RequestException as e:
        if not quiet:
            console.print(f"[bold red]Connection Error:[/bold red] {e}")
        return None

def select_wallet():
    """List available wallets and let the user select one."""
    global CURRENT_WALLET
    console.print("\n[bold cyan]Fetching Available Wallets...[/bold cyan]")
    wallets = call_rpc("listwallets", [], use_wallet=False)
    
    if not wallets:
        console.print("[yellow]No wallets loaded in Bitcoin Core.[/yellow]")
        return

    table = Table(title="Available Wallets")
    table.add_column("ID", style="magenta")
    table.add_column("Wallet Name", style="green")
    
    for i, name in enumerate(wallets):
        table.add_row(str(i+1), name)
    
    console.print(table)
    choice = console.input("[bold yellow]Select a wallet number (or press Enter to cancel): [/bold yellow]").strip()
    
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(wallets):
            CURRENT_WALLET = wallets[idx]
            console.print(f"[bold green]Wallet selected: {CURRENT_WALLET}[/bold green]")
        else:
            console.print("[bold red]Invalid selection.[/bold red]")

def show_blockchain_info():
    """CHALLENGE 1: Show general blockchain status."""
    console.print("\n[bold cyan]Fetching Blockchain Info (RPC)...[/bold cyan]")
    info = call_rpc("getblockchaininfo", use_wallet=False)
    
    if info:
        table = Table(title="Bitcoin Core Status")
        table.add_column("Property", style="magenta")
        table.add_column("Value", style="green")
        
        table.add_row("Chain", info.get('chain'))
        table.add_row("Blocks", str(info.get('blocks')))
        table.add_row("Headers", str(info.get('headers')))
        table.add_row("Difficulty", f"{info.get('difficulty'):.2f}")
        table.add_row("Pruned", "Yes" if info.get('pruned') else "No")
        
        console.print(table)

def check_wallet_balance():
    """CHALLENGE 2: Check the total wallet balance."""
    console.print("\n[bold cyan]Fetching Wallet Balance...[/bold cyan]")
    balance = call_rpc("getbalance")
    
    if balance is not None:
        panel_content = f"Total Balance: [bold green]{balance:.8f} BTC[/bold green]"
        console.print(Panel(panel_content, title="Wallet Status", expand=False))

def list_recent_transactions():
    """CHALLENGE 3: List the 10 most recent wallet transactions."""
    console.print("\n[bold cyan]Fetching Recent Transactions...[/bold cyan]")
    # listtransactions [label] [count] [skip]
    txs = call_rpc("listtransactions", ["*", 10])
    
    if txs:
        table = Table(title="Recent Wallet Transactions")
        table.add_column("Category", style="yellow")
        table.add_column("Amount (BTC)", justify="right")
        table.add_column("Confirmations", justify="right")
        table.add_column("TXID", style="magenta", no_wrap=True)
        
        for tx in txs:
            color = "green" if tx['category'] in ['receive', 'generate'] else "red"
            table.add_row(
                tx['category'],
                f"[{color}]{tx['amount']:.8f}[/{color}]",
                str(tx.get('confirmations', 0)),
                tx.get('txid', 'N/A')
            )
        
        console.print(table)

def decode_transaction():
    """CHALLENGE 4: Decode a specific transaction."""
    txid = console.input("\n[bold yellow]Enter TXID to decode: [/bold yellow]").strip()
    if not txid:
        return

    if len(txid) != 64:
        console.print(f"[bold red]Input Error:[/bold red] A Bitcoin TXID must be exactly 64 characters. You entered {len(txid)} characters.")
        console.print("[yellow]Tip: Make sure to copy the ENTIRE long string from the 'Recent Transactions' list.[/yellow]")
        return

    # Try 1: getrawtransaction (Works for mempool or if txindex=1)
    tx = call_rpc("getrawtransaction", [txid, True], quiet=True)
    
    # Try 2: If Try 1 failed, try gettransaction (Works for wallet transactions)
    if not tx:
        wallet_tx = call_rpc("gettransaction", [txid], quiet=True)
        if wallet_tx and 'hex' in wallet_tx:
            # We found it in the wallet! Now decode the raw hex.
            tx = call_rpc("decoderawtransaction", [wallet_tx['hex']], quiet=False)

    # Try 3: Automated search in recent blocks
    if not tx:
        console.print("[yellow]Transaction not found in mempool or wallet. Scanning recent blocks...[/yellow]")
        blockchain_info = call_rpc("getblockchaininfo", use_wallet=False)
        if blockchain_info:
            current_height = blockchain_info['blocks']
            # Scan the last 10 blocks
            for height in range(current_height, current_height - 10, -1):
                block_hash = call_rpc("getblockhash", [height], use_wallet=False, quiet=True)
                if block_hash:
                    # Try to get the raw transaction using this specific block hash
                    candidate_tx = call_rpc("getrawtransaction", [txid, True, block_hash], quiet=True)
                    if candidate_tx:
                        tx = candidate_tx
                        console.print(f"[bold green]Found in block {height}![/bold green]")
                        break
    
    # Try 4: Manual block hash fallback (last resort)
    if not tx:
        block_hash = console.input("[bold yellow]Not found in last 10 blocks. Enter a specific Block Hash if known: [/bold yellow]").strip()
        if block_hash:
            tx = call_rpc("getrawtransaction", [txid, True, block_hash], quiet=False)

    if tx:
        table = Table(title=f"Transaction Decoder")
        table.add_column("Field", style="magenta")
        table.add_column("Value", style="green")
        
        table.add_row("TXID", tx['txid'])
        table.add_row("Size", f"{tx['size']} bytes")
        table.add_row("Confirmations", str(tx.get('confirmations', 0)))
        
        console.print(table)
        
        console.print("\n[bold]Inputs (Vin):[/bold]")
        for vin in tx['vin']:
            if 'coinbase' in vin:
                rprint(f"  [yellow]COINBASE (Mining Reward)[/yellow]")
            else:
                rprint(f"  Spent TX: {vin['txid']} Vout: {vin['vout']}")
                
        console.print("\n[bold]Outputs (Vout):[/bold]")
        for vout in tx['vout']:
            addr = vout.get('scriptPubKey', {}).get('address', 'Unknown/N/A')
            # In some older Bitcoin versions, it might be in 'addresses' list
            if addr == 'Unknown/N/A' and 'addresses' in vout.get('scriptPubKey', {}):
                 addr = vout['scriptPubKey']['addresses'][0]
            
            rprint(f"  Address: {addr} | Value: [green]{vout['value']:.8f} BTC[/green]")

def show_block_details():
    """CHALLENGE 5: Show details of a block."""
    block_input = console.input("\n[bold yellow]Enter Block Hash or Height: [/bold yellow]").strip()
    if not block_input:
        return

    # If it's a height (number), get the hash first
    block_hash = block_input
    if block_input.isdigit():
        block_hash = call_rpc("getblockhash", [int(block_input)])
        if not block_hash:
            return
    elif len(block_input) != 64:
        console.print(f"[bold red]Input Error:[/bold red] A Block Hash must be 64 characters. You entered {len(block_input)}.")
        return

    block = call_rpc("getblock", [block_hash])
    if block:
        table = Table(title=f"Block Explorer")
        table.add_column("Field", style="magenta")
        table.add_column("Value", style="green")
        
        table.add_row("Height", str(block['height']))
        table.add_row("Hash", block['hash'])
        table.add_row("Transactions", str(len(block['tx'])))
        table.add_row("Size", f"{block['size']} bytes")
        table.add_row("Difficulty", f"{block['difficulty']:.2f}")
        table.add_row("Median Time", str(block['mediantime']))
        
        console.print(table)

def main_menu():
    """Main application loop."""
    global CURRENT_WALLET
    while True:
        wallet_display = f" [Active: {CURRENT_WALLET}]" if CURRENT_WALLET else " [No Wallet Selected]"
        console.print(Panel.fit(
            "[1] Show Blockchain Info\n"
            "[2] Check Wallet Balance\n"
            "[3] List Recent Transactions\n"
            "[4] Decode a Transaction\n"
            "[5] Display Block Details\n"
            "[6] Select/Change Wallet\n"
            "[Q] Quit",
            title=f"Bitcoin RPC Explorer (Regtest){wallet_display}",
            border_style="blue"
        ))
        
        choice = console.input("[bold]Select an option: [/bold]").upper()
        
        if choice == '1':
            show_blockchain_info()
        elif choice == '2':
            check_wallet_balance()
        elif choice == '3':
            list_recent_transactions()
        elif choice == '4':
            decode_transaction()
        elif choice == '5':
            show_block_details()
        elif choice == '6':
            select_wallet()
        elif choice == 'Q':
            console.print("[bold green]Goodbye![/bold green]")
            sys.exit()
        else:
            console.print("[bold red]Invalid option. Please try again.[/bold red]")

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n[bold green]Goodbye![/bold green]")
        sys.exit()
