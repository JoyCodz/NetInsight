import subprocess
import platform
import socket
import concurrent.futures
from mac_vendor_lookup import MacLookup

def _get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

def _ping_host(ip):
    cmd = ['ping', '-c', '1', '-W', '1', ip] if platform.system() == "Linux" else ['ping', '-n', '1', '-w', '100', ip]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def _is_ipv4(addr):
    return '.' in addr and ':' not in addr

def discover_devices():
    system = platform.system()
    local_ip = _get_local_ip()
    devices = []
    seen_ips = set()

    # 1. Ping sweep to populate ARP cache
    if local_ip != '127.0.0.1':
        base = '.'.join(local_ip.split('.')[:3]) + '.'
        with concurrent.futures.ThreadPoolExecutor(max_workers=100) as pool:
            pool.map(_ping_host, [f"{base}{i}" for i in range(1, 255)])

    # 2. Read neighbor/ARP cache
    try:
        if system == "Linux":
            res = subprocess.run(['ip', 'neigh'], capture_output=True, text=True)
            for line in res.stdout.split('\n'):
                if 'lladdr' not in line:
                    continue
                parts = line.split()
                ip = parts[0]
                if not _is_ipv4(ip) or ip == local_ip:
                    continue
                mac = parts[parts.index('lladdr') + 1]
                if ip not in seen_ips:
                    seen_ips.add(ip)
                    devices.append({"ip": ip, "mac": mac})

        elif system == "Windows":
            res = subprocess.run(['arp', '-a'], capture_output=True)
            output = res.stdout.decode('cp1252', errors='replace')
            for line in output.split('\n'):
                parts = line.split()
                if len(parts) == 3 and parts[2].lower() in ('dynamic', 'static'):
                    ip, mac = parts[0], parts[1].replace('-', ':')
                    if ip != local_ip and ip not in seen_ips:
                        seen_ips.add(ip)
                        devices.append({"ip": ip, "mac": mac})
    except Exception:
        pass

    if not devices:
        return devices

    # 3. Resolve hostnames concurrently
    def resolve(dev):
        try:
            dev["hostname"] = socket.gethostbyaddr(dev["ip"])[0]
        except Exception:
            dev["hostname"] = "Unknown"
        return dev

    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as pool:
        devices = list(pool.map(resolve, devices))

    # 4. Offline MAC vendor lookup (no network call)
    try:
        mac_db = MacLookup()
        for dev in devices:
            try:
                dev["vendor"] = mac_db.lookup(dev["mac"])
            except Exception:
                dev["vendor"] = "Unknown"
    except Exception:
        for dev in devices:
            dev["vendor"] = "Unknown"

    return devices
