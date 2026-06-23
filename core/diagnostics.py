import subprocess
import platform

def run_ping(target):
    target = target.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
    system = platform.system()
    try:
        if system == "Linux":
            res = subprocess.run(['ping', '-c', '4', target], capture_output=True, text=True)
            return {"target": target, "output": res.stdout}
        else:
            res = subprocess.run(['ping', '-n', '4', target], capture_output=True)
            return {"target": target, "output": res.stdout.decode('cp1252', errors='replace')}
    except Exception as e:
        return {"target": target, "output": f"Error: {e}"}
