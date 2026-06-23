import subprocess
import platform
import re

def get_wifi_networks():
    system = platform.system()
    networks = []

    if system == "Linux":
        try:
            res = subprocess.run(
                ['nmcli', '-t', '-f', 'BSSID,SSID,SIGNAL,SECURITY,FREQ', 'dev', 'wifi'],
                capture_output=True, text=True, check=True
            )
            for line in res.stdout.strip().split('\n'):
                if not line:
                    continue
                parts = re.split(r'(?<!\\):', line)
                if len(parts) >= 5:
                    networks.append({
                        "bssid": parts[0].replace('\\:', ':'),
                        "ssid": parts[1].replace('\\:', ':') or "Hidden Network",
                        "signal": int(parts[2]) if parts[2].isdigit() else 0,
                        "security": parts[3],
                        "frequency": str(parts[4]),
                    })
        except Exception:
            pass

    elif system == "Windows":
        try:
            res = subprocess.run(
                ['netsh', 'wlan', 'show', 'networks', 'mode=bssid'],
                capture_output=True
            )
            output = res.stdout.decode('cp1252', errors='replace')
            ssid = bssid = auth = ""
            sig = 0
            for line in output.split('\n'):
                line = line.strip()
                if line.startswith("SSID") and not line.startswith("BSSID"):
                    ssid = line.split(":", 1)[-1].strip()
                elif line.startswith("Authentication") or "Autenticaci" in line:
                    auth = line.split(":", 1)[-1].strip()
                elif line.startswith("BSSID"):
                    bssid = line.split(":", 1)[-1].strip()
                elif "Signal" in line or "Se" in line and "%" in line:
                    digits = ''.join(filter(str.isdigit, line.split(":", 1)[-1]))
                    sig = int(digits) if digits else 0
                elif "Channel" in line or "Canal" in line:
                    digits = ''.join(filter(str.isdigit, line.split(":", 1)[-1]))
                    if digits:
                        ch = int(digits)
                        freq = 2412 + (ch - 1) * 5 if ch <= 14 else 5000 + ch * 5
                        networks.append({
                            "ssid": ssid or "Hidden Network",
                            "bssid": bssid,
                            "signal": sig,
                            "security": auth,
                            "frequency": str(freq),
                        })
        except Exception:
            pass

    # Deduplicate by BSSID, keep strongest signal
    seen = {}
    for n in networks:
        key = n['bssid']
        if key not in seen or seen[key]['signal'] < n['signal']:
            seen[key] = n
    return sorted(seen.values(), key=lambda x: x['signal'], reverse=True)
