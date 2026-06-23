import subprocess
import platform
import re

def test_packet_loss(target="8.8.8.8"):
    system = platform.system()
    loss = 100.0

    try:
        if system == "Linux":
            res = subprocess.run(['ping', '-c', '10', target], capture_output=True, text=True)
            output = res.stdout
        else:
            res = subprocess.run(['ping', '-n', '10', target], capture_output=True)
            output = res.stdout.decode('cp1252', errors='replace')

        # Works on both platforms: matches "0% packet loss" or "(0% loss)" etc.
        match = re.search(r'(\d+(?:\.\d+)?)\s*%', output)
        if match:
            loss = float(match.group(1))
    except Exception:
        pass

    if loss == 0:
        status = "Good"
    elif loss <= 5:
        status = "Warning"
    elif loss < 100:
        status = "Critical"
    else:
        status = "Offline"

    return {"target": target, "loss_percentage": loss, "status": status}
