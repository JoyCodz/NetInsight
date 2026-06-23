# NetInsight

A cross-platform network diagnostic suite with an interactive Terminal UI.

Scan Wi-Fi networks, analyze channel congestion, check router health, discover local devices, test packet loss, and ping any target — all from a single, mouse-operable terminal dashboard.

## Features

| Module | What it does |
|--------|-------------|
| **Wi-Fi Scanner** | Lists nearby networks with SSID, BSSID, signal strength, security, and frequency |
| **Channel Analyzer** | Recommends the least congested 2.4 GHz channel (1, 6, or 11) |
| **Router Health** | Pings your default gateway and reports latency |
| **Packet Loss** | Sends 10 ICMP packets to 8.8.8.8 and measures loss percentage |
| **Device Discovery** | ARP/neighbor sweep with hostname resolution and MAC vendor lookup |
| **Ping** | Ping any IP or domain — accepts full URLs like `https://www.google.com/search` |

## Requirements

- Python 3.10+
- Linux: `nmcli` (usually pre-installed with NetworkManager)
- Windows: `netsh` (built-in)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Launch the interactive TUI
python tui.py

# Or use the CLI for quick one-off commands
python cli.py --help
python cli.py wifi
python cli.py discover
python cli.py ping google.com
```

## TUI Keybindings

| Key | Action |
|-----|--------|
| Click any sidebar button | Run that module |
| `r` | Refresh current module |
| `q` | Quit |
| Type in the ping box + `Enter` | Ping a custom target |
| **Live Monitor** button | Auto-refresh every 2 seconds |

## Building Portable Executables

### Linux

```bash
pip install pyinstaller
pyinstaller --onefile --name NetInsight tui.py
# Output: dist/NetInsight
```

### Windows

Build natively on a Windows machine:

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller --onefile --name NetInsight tui.py
# Output: dist\NetInsight.exe
```

Or cross-compile from Linux using Wine:

```bash
# One-time setup
wget -qO python-installer.exe https://www.python.org/ftp/python/3.12.5/python-3.12.5-amd64.exe
export WINEPREFIX="$(pwd)/.wine_build" WINEDEBUG=-all
wine python-installer.exe /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
PYTHON=$(find $WINEPREFIX -name python.exe | grep Python312 | head -1)
wine "$PYTHON" -m pip install -r requirements.txt pyinstaller

# Build
wine "$PYTHON" -m PyInstaller --onefile --name NetInsight_Windows.exe tui.py
# Output: dist/NetInsight_Windows.exe

# Cleanup (~1.8 GB)
rm -rf .wine_build build python-installer.exe *.spec
```

## Project Structure

```
├── tui.py                 # Interactive Terminal UI (Textual)
├── cli.py                 # CLI interface (Typer + Rich)
├── core/
│   ├── network.py         # Wi-Fi scanning (nmcli / netsh)
│   ├── channels.py        # Channel congestion analysis
│   ├── router.py          # Gateway detection & health check
│   ├── packet_loss.py     # ICMP packet loss measurement
│   ├── discovery.py       # ARP sweep + hostname + MAC vendor
│   └── diagnostics.py     # Ping utility
└── requirements.txt
```

## License

MIT
