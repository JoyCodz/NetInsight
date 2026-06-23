import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from core.network import get_wifi_networks
from core.channels import get_channel_recommendations
from core.router import check_router_health
from core.packet_loss import test_packet_loss
from core.discovery import discover_devices
from core.diagnostics import run_ping

app = typer.Typer(help="NetInsight CLI - Network Diagnostics & Wi-Fi Analyzer")
console = Console()

@app.command()
def wifi():
    """Scan and list nearby Wi-Fi networks."""
    with console.status("[bold cyan]Scanning for Wi-Fi networks..."):
        networks = get_wifi_networks()

    if not networks:
        console.print("[yellow]No networks found. Check your Wi-Fi adapter.[/yellow]")
        return

    table = Table(title="Available Wi-Fi Networks", header_style="bold magenta")
    table.add_column("SSID", style="cyan")
    table.add_column("BSSID", style="dim")
    table.add_column("Signal", justify="right")
    table.add_column("Security")
    table.add_column("Freq", justify="right")

    for net in networks:
        sig = net['signal']
        color = "green" if sig > 70 else ("yellow" if sig > 40 else "red")
        table.add_row(net['ssid'], net['bssid'], f"[{color}]{sig}[/{color}]", net['security'], str(net['frequency']))
    console.print(table)

@app.command()
def channels():
    """Analyze channel congestion and get recommendations."""
    with console.status("[bold yellow]Analyzing 2.4GHz frequencies..."):
        data = get_channel_recommendations()
    console.print(Panel.fit(
        f"[bold cyan]Recommended 2.4GHz Channel:[/] [bold green]{data['recommended_24ghz']}[/]\n\n"
        f"{data['message']}\n\n[bold]Usage:[/] {data['channel_usage_24ghz']}",
        title="Channel Analyzer", border_style="yellow"
    ))

@app.command()
def router():
    """Check default gateway latency."""
    with console.status("[bold blue]Pinging Default Gateway..."):
        data = check_router_health()
    color = "bold green" if data['healthy'] else "bold red"
    status = "HEALTHY" if data['healthy'] else "DEGRADED"
    console.print(Panel.fit(
        f"Gateway: [bold]{data['gateway']}[/]\nLatency: [bold cyan]{data['latency_ms']} ms[/]\nStatus: [{color}]{status}[/{color}]",
        title="Router Health", border_style="blue"
    ))

@app.command()
def packet_loss():
    """Test packet loss by pinging 8.8.8.8."""
    with console.status("[bold magenta]Sending ICMP requests..."):
        data = test_packet_loss()
    color = "green" if data['status'] == "Good" else ("yellow" if data['status'] == "Warning" else "red")
    console.print(Panel.fit(
        f"Target: [bold]{data['target']}[/]\nPacket Loss: [{color}]{data['loss_percentage']}%[/{color}]\nStatus: [{color}]{data['status']}[/{color}]",
        title="Packet Loss", border_style=color
    ))

@app.command()
def discover():
    """Discover devices on your local network."""
    with console.status("[bold green]Sweeping local subnet..."):
        devices = discover_devices()

    if not devices:
        console.print("[yellow]No devices found. Run with elevated privileges for better results.[/yellow]")
        return

    table = Table(title="Discovered Devices", header_style="bold green")
    table.add_column("IP Address", style="cyan")
    table.add_column("MAC Address", style="magenta")
    table.add_column("Hostname", style="yellow")
    table.add_column("Manufacturer", style="green")
    for dev in devices:
        table.add_row(dev['ip'], dev['mac'], dev.get('hostname', 'Unknown'), dev.get('vendor', 'Unknown'))
    console.print(table)

@app.command()
def ping(target: str):
    """Ping a target domain or IP."""
    with console.status(f"[bold white]Pinging {target}..."):
        result = run_ping(target)
    console.print(Panel(result['output'], title=f"Ping: {target}", border_style="white"))

if __name__ == "__main__":
    app()
