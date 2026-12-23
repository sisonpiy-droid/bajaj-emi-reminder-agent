"""Read calls from Bolna's records: what was said, tool calls, reply time and cost.
Run: python scripts/report.py <call id> [more ids]       one block per call
     python scripts/report.py --stats <call id> ...      totals only

Reply time = Bolna's log time from the caller's final words (transcriber response) to the first
audio sent back (synthesizer response). It leaves out the 300 ms end-of-speech wait and the network."""
import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import bolna


def read(run_id):
    r = bolna.call("GET", f"/executions/{run_id}")
    log = bolna.call("GET", f"/executions/{run_id}/log").get("data", [])
    heard, asked, replies, api, lines = None, None, [], [], []
    for x in sorted((x for x in log if x.get("created_at")), key=lambda x: x["created_at"]):
        t = datetime.fromisoformat(str(x["created_at"]).replace("Z", "+00:00"))
        what, data = (x.get("component"), x.get("type")), x.get("data") or ""
        data = " ".join((data if isinstance(data, str) else json.dumps(data)).split())
        if what == ("transcriber", "response"):
            heard = t
            lines.append("  caller: " + data)
        elif what == ("synthesizer", "response"):
            if heard:
                replies.append((t - heard).total_seconds())
                heard = None
            lines.append("  Asha:   " + data)
        elif what == ("function_call", "request"):
            asked = None if "called_fun" in data else t   # end_call is not a loan system call
            lines.append("    TOOL > " + data[:200])
        elif what == ("function_call", "response"):
            if asked:
                api.append((t - asked).total_seconds())
                asked = None
            lines.append("    TOOL < " + data[:260])
    return {"id": run_id, "status": r["status"], "cents": r["total_cost"], "seconds": r.get("conversation_duration"), "replies": replies, "api": api, "lines": lines}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    with ThreadPoolExecutor(6) as pool:
        calls = list(pool.map(read, ids))
    if "--stats" not in sys.argv:
        for c in calls:
            print(f"== {c['id'][:8]} {c['status']} {c['seconds']}s {c['cents']}c replies", [round(x, 2) for x in c["replies"]])
            print("\n".join(c["lines"]))
    rep, api = [x for c in calls for x in c["replies"]], [x for c in calls for x in c["api"]]
    cost = [c["cents"] for c in calls if c["cents"]]
    for name, v in (("reply seconds", rep), ("tool API seconds", api), ("cost in cents", cost), ("call seconds", [c["seconds"] for c in calls if c["seconds"]])):
        if v:
            print(f"{name}: median {statistics.median(v):.2f}, worst {max(v):.2f}, count {len(v)}")
