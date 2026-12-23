"""Copy the tested agent from the development (Gmail) Bolna account to the submitted (Mesa) one.
Needs MESA_BOLNA_API_KEY in .env.txt. Makes no calls.

python scripts/mesa.py copy          create or update the Mesa agent, then compare it with the tested one
python scripts/mesa.py compare       list every difference between the two stored agents
python scripts/mesa.py key           create the call key for the grader's page (3 minutes a call, 30 calls a day)
python scripts/call_lab.py, then http://localhost:8765/?mesa    scripted call through the Mesa call key
python scripts/mesa.py page mesa     point the call page at Mesa ("page gmail" switches back)
"""
import json
import re
import sys

import bolna

MESA, GMAIL = "MESA_BOLNA_API_KEY", "BOLNA_API_KEY"
NAME = "Bajaj AI MRS 4"
ID_FILE, PAGE, SAVED = bolna.ROOT / "agent_id_mesa.txt", bolna.ROOT / "docs/index.html", bolna.ROOT / "page_accounts.json"
# Set by Bolna for each account or save, not part of the agent's behaviour.
OWN = {"id", "agent_id", "created_at", "updated_at", "created_by", "user_id", "source_agent_id", "parent_agent_id", "agent_version_id", "creation_source", "ingest_lookup_key"}


def flat(o, path=""):
    if isinstance(o, dict):
        return {k: v for key in o if key not in OWN for k, v in flat(o[key], f"{path}/{key}").items()}
    if isinstance(o, list):
        return {k: v for i, x in enumerate(o) for k, v in flat(x, f"{path}[{i}]").items()}
    return {path: o}


def stored(agent_id, account):
    """The agent as Bolna stores it. Call outcomes are listed there by ID, so swap in what they ask."""
    a = bolna.call("GET", "/v2/agent/" + agent_id, account=account)
    outcomes = [bolna.call("GET", "/dispositions/" + d, account=account) for d in a.get("dispositions") or []]
    a["dispositions"] = {o["name"]: {k: o.get(k) for k in ("question", "model", "is_subjective", "subjective_type")} for o in outcomes}
    return a


def compare():
    a = flat(stored(bolna.agent_file(False).read_text().strip(), GMAIL))
    b = flat(stored(ID_FILE.read_text().strip(), MESA))
    diff = [k for k in sorted(set(a) | set(b)) if a.get(k, "absent") != b.get(k, "absent")]
    hide = [k for k in (bolna.env(MESA), bolna.env(GMAIL), bolna.class_key()) if k]
    def show(v):
        v = json.dumps(v, ensure_ascii=False)
        for h in hide:
            v = v.replace(h, "<hidden>")
        return v[:110]
    print(f"compared {len(set(a) | set(b))} settings, {len(diff)} differ")
    for k in diff:
        print("  ", k, "| tested:", show(a.get(k, "absent")), "| Mesa:", show(b.get(k, "absent")))
    return diff


def copy():
    assert bolna.env(MESA) and bolna.env(MESA) != bolna.env(GMAIL), "the Mesa key is missing, or is the same as the Gmail key"
    config = bolna.build()
    config["agent_config"]["agent_name"] = NAME
    if ID_FILE.exists():
        bolna.call("PUT", "/v2/agent/" + ID_FILE.read_text().strip(), config, MESA)
    else:
        r = bolna.call("POST", "/v2/agent", config, MESA)
        ID_FILE.write_text(r["agent_id"])
        bolna.add_extractions(r["agent_id"], MESA)
    print("Mesa agent", ID_FILE.read_text().strip())
    compare()


def key():
    want = {"name": "emi-grader-page", "allowed_domains": ["sisonpiy-droid.github.io", "localhost"], "allowed_variables": ["timezone"],
            "max_concurrent_calls": 2, "per_minute_limit": 4, "per_day_limit": 30, "per_ip_minute_limit": 3, "per_ip_day_limit": 15, "max_call_seconds": 180}
    have = [k for k in bolna.call("GET", "/web-call/public-keys", account=MESA)["keys"] if k["name"] == want["name"]]
    k = have[0] if have else bolna.call("POST", "/web-call/public-keys", want, MESA)
    print({x: k[x] for x in want}, "| as asked:", all(k[x] == want[x] for x in want))
    saved = json.loads(SAVED.read_text())
    saved["mesa"] = {"agent": ID_FILE.read_text().strip(), "key": k["key"]}
    SAVED.write_text(json.dumps(saved, indent=1) + "\n")


def page(account):
    s, h = json.loads(SAVED.read_text())[account], PAGE.read_text(encoding="utf-8")
    h, a = re.subn(r'agent-id="[^"]+"', f'agent-id="{s["agent"]}"', h)
    h, b = re.subn(r'public-key="[^"]+"', f'public-key="{s["key"]}"', h)
    assert a == b == 1
    PAGE.write_text(h, encoding="utf-8", newline="\n")
    print("page now uses", account, s["agent"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1:] or [""]
    {"copy": copy, "compare": compare, "key": key, "page": lambda: page(cmd[1])}.get(cmd[0], lambda: sys.exit(__doc__))()
