import re
from core.network import get_wifi_networks

FREQ_TO_CHAN = {
    2412:1, 2417:2, 2422:3, 2427:4, 2432:5, 2437:6, 2442:7,
    2447:8, 2452:9, 2457:10, 2462:11, 2467:12, 2472:13, 2484:14
}

def get_channel_recommendations():
    networks = get_wifi_networks()
    usage = {ch: 0 for ch in range(1, 15)}

    for net in networks:
        freq_raw = net.get('frequency', '')
        match = re.search(r'\d+', str(freq_raw))
        if match:
            freq = int(match.group())
            ch = FREQ_TO_CHAN.get(freq)
            if ch:
                usage[ch] += 1

    best = min([1, 6, 11], key=lambda c: usage[c])
    return {
        "channel_usage_24ghz": usage,
        "recommended_24ghz": best,
        "message": f"Channel {best} has the least interference among non-overlapping channels (1, 6, 11)."
    }
