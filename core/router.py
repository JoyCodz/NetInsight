import subprocess
import platform
import re

def get_default_gateway():
    system = platform.system()
    try:
        if system == "Linux":
            res = subprocess.run(['ip', 'route'], capture_output=True, text=True)
            for line in res.stdout.split('\n'):
                if 'default via' in line:
                    return line.split()[2]
        elif system == "Windows":
            res = subprocess.run(['route', 'print', '0.0.0.0'], capture_output=True)
            output = res.stdout.decode('cp1252', errors='replace')
            for line in output.split('\n'):
                parts = line.split()
                # Look for: 0.0.0.0  0.0.0.0  <gateway>  ...
                if len(parts) >= 3 and parts[0] == '0.0.0.0' and parts[1] == '0.0.0.0':
                    return parts[2]
    except Exception:
        pass
    return None

def check_router_health():
    gateway = get_default_gateway()
    healthy = False
    latency_ms = 0.0

    if gateway:
        system = platform.system()
        try:
            if system == "Linux":
                res = subprocess.run(['ping', '-c', '1', '-W', '1', gateway], capture_output=True, text=True)
            else:
                res = subprocess.run(['ping', '-n', '1', '-w', '1000', gateway], capture_output=True)
                res = type(res)(res.args, res.returncode,
                               res.stdout.decode('cp1252', errors='replace'),
                               res.stderr.decode('cp1252', errors='replace') if res.stderr else '')

            match = re.search(r'time[=<]\s*(\d+\.?\d*)\s*ms', res.stdout, re.IGNORECASE)
            if match:
                latency_ms = float(match.group(1))
                healthy = True
        except Exception:
            pass

    return {"gateway": gateway or "Unknown", "healthy": healthy, "latency_ms": latency_ms}
