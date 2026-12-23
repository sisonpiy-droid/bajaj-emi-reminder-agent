"""Measure the silence a caller really hears, from the call recordings.
Run: python scripts/audio_gaps.py <call id> [more ids]

Asha and the caller are on separate channels. Reply = the caller stops speaking, then Asha starts.
Tool wait = Asha stops her "one moment" line, then speaks again. Needs ffmpeg."""
import array
import os
import statistics
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import bolna

CACHE = bolna.ROOT / ".recordings"


class DropKeyOnRedirect(urllib.request.HTTPRedirectHandler):
    """Bolna redirects to a storage host, which must not receive our key."""
    def redirect_request(self, *a):
        r = super().redirect_request(*a)
        if r:
            r.headers.pop("Authorization", None)
            r.unredirected_hdrs.pop("Authorization", None)
        return r


def recording(run_id):
    f = CACHE / f"{run_id}.flac"
    if not f.exists():
        CACHE.mkdir(exist_ok=True)
        url = bolna.call("GET", f"/executions/{run_id}")["telephony_data"]["recording_url"]
        assert url.startswith("https://api.bolna.ai/"), "unexpected recording host"
        op = urllib.request.build_opener(DropKeyOnRedirect, urllib.request.HTTPSHandler(context=bolna.SSL))
        f.write_bytes(op.open(urllib.request.Request(url, headers={"Authorization": "Bearer " + bolna.env(os.environ.get("BOLNA_ACCOUNT", "BOLNA_API_KEY"))}), timeout=60).read())
    return f


def speech(f, channel, rate=8000, win=0.05):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", f"pan=mono|c0=c{channel}", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a, n, out = array.array("h", raw), int(rate * win), []
    for i in range(0, len(a) - n, n):
        if (sum(x * x for x in a[i:i + n]) / n) ** 0.5 > 250:
            t = i / rate
            if out and t - out[-1][1] < 0.7:
                out[-1][1] = t + win
            else:
                out.append([t, t + win])
    return [s for s in out if s[1] - s[0] > 0.2]


def gaps(segments):
    """segments: (start, end, channel). The first speaker is Asha."""
    s = sorted(segments)
    asha = s[0][2]
    pairs = [(y[0] - x[1], x[2], y[2]) for x, y in zip(s, s[1:])]
    return [g for g, a, b in pairs if a != asha == b], [g for g, a, b in pairs if a == asha == b]


assert gaps([(0, 2, 1), (5, 6, 0), (8, 9, 1), (10, 11, 1)]) == ([2], [1])   # self-check

if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        files = list(pool.map(recording, sys.argv[1:]))
        found = list(pool.map(lambda f: gaps([(*x, c) for c in (0, 1) for x in speech(f, c)]), files))
    for run_id, (r, t) in zip(sys.argv[1:], found):
        print(run_id[:8], "reply", [round(x, 2) for x in r], "| Asha to Asha", [round(x, 2) for x in t])
    for name, v in (("reply heard by the caller", [x for r, _ in found for x in r if x >= 0]), ("wait after 'one moment'", [x for _, t in found for x in t if x < 8])):
        print(f"{name}: median {statistics.median(v):.2f} s, worst {max(v):.2f} s, count {len(v)}, over 3 s: {sum(x > 3 for x in v)}")
