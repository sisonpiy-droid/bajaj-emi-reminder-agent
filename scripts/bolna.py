"""Build the Bolna agent from prompt.md + tools/*.json and push it through the API.

python scripts/bolna.py check             build the config locally, send nothing
python scripts/bolna.py voices            list Sarvam voices
python scripts/bolna.py push              create the agent, or update it if it exists
python scripts/bolna.py push --broken     separate test copy with a wrong class key (test 16)
python scripts/bolna.py runs              list recent calls
python scripts/bolna.py run <id>          print one call: turns, tool calls, latency, outcome

.env.txt (gitignored): BOLNA_API_KEY=...   TRANSFER_NUMBER=+91...
"""
import json, re, ssl, sys, urllib.error, urllib.request
from pathlib import Path
import certifi

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.bolna.ai"
SSL = ssl.create_default_context(cafile=certifi.where())

WELCOME = {
    "en": "Hello, this is Asha, an AI assistant calling from Bajaj Finance. This call is recorded. Am I speaking with the account holder?",
    "hi": "नमस्ते, मैं आशा हूँ, बजाज फाइनेंस की एआई असिस्टेंट। यह कॉल रिकॉर्ड हो रही है। क्या मैं खाताधारक से बात कर रही हूँ?",
}
HINDI = "\n\nLANGUAGE\nThe borrower is speaking Hindi. Reply in simple spoken Hindi in Devanagari, as a woman (रही हूँ). Keep every amount and date the same. Translate tool messages and fixed lines into Hindi."
ENGLISH = "\n\nLANGUAGE\nReply in simple Indian English."
HANGUP = "End the call as soon as the matter is finished: a promise or payment link was just confirmed, the EMI is already paid, the person is not the borrower and was asked for a call-back time, a busy person was asked for a better time, verification failed twice, a dispute, hardship or system error was sent to customer support, or the person says bye. Say the goodbye and end in the same turn; do not wait for a reply to the goodbye. Never end while you are waiting for an answer to a question or a tool is running."
HELPLINE = "I can't connect you here. Please contact Bajaj Finance customer support."
NO_TRANSFER = [
    ('Let me connect you to a person," then transfer.', 'Please contact Bajaj Finance customer support."'),
    ("Shall I connect you to a person?", "Bajaj Finance customer support can help."),
    ('If transfer is not possible: "' + HELPLINE + '"', 'Transfer is off. For any transfer or person, say: "' + HELPLINE + '"'),
    ("One caring line, then transfer.", "One caring line, then the line below."),
]
VOICE = {"model": "bulbul:v3", "voice_id": "priya"}
BACKUP_VOICE = {"en": ("en-IN-NeerjaNeural", "en-IN"), "hi": ("hi-IN-SwaraNeural", "hi-IN")}   # Azure, used only if Sarvam fails


EXTRACTIONS = [
    ("call_outcome", "text", "What was the outcome of this call? Answer with exactly one of: promise_recorded, payment_link_created, already_paid, transferred, not_borrower, not_verified, loan_not_found, no_outcome. Use promise_recorded or payment_link_created only if the tool confirmed it."),
    ("ptp_date", "text", "If record_promise_to_pay succeeded, give the promised date as YYYY-MM-DD. Otherwise answer none."),
    ("escalate", "boolean", "Does a human need to follow up? True for a dispute, hardship, a request for a person, a failed tool, or a transfer that did not connect."),
]


def env(name):
    m = re.search(rf"^\s*{name}\s*=[ \t]*(\S+)", (ROOT / ".env.txt").read_text(encoding="utf-8-sig"), re.M)
    return m.group(1).strip("\"'") if m else None


def class_key():
    keys = set(re.findall(r"mesa-s1-[A-Za-z0-9]+", (ROOT / "pack.txt").read_text(encoding="utf-8")))
    assert len(keys) == 1, "expected one class key in pack.txt"
    return keys.pop()


def build(broken=False):
    prompt = (ROOT / "prompt.md").read_text(encoding="utf-8").strip()
    if not env("TRANSFER_NUMBER"):   # no transfer tool, so she must never say she is connecting anyone
        for old, new in NO_TRANSFER:
            assert prompt.count(old) == 1, old
            prompt = prompt.replace(old, new)
    assert len(prompt.split()) < 600, len(prompt.split())
    tools, params = [], {}
    for f in sorted((ROOT / "tools").glob("*.json")):
        t = json.loads(f.read_text(encoding="utf-8"))
        v = t.pop("value")
        names = set(t["parameters"]["properties"])
        assert names == set(v["param"]) == set(t["parameters"]["required"]), f.name
        assert all(v["param"][n] == f"%({n})s" for n in names), f.name
        assert v["api_token"] == "Bearer <CLASS_KEY>", f.name
        v["api_token"] = "Bearer " + ("wrong-key-for-test-16" if broken else class_key())
        tools.append(t)
        params[t["name"]] = v
    number = env("TRANSFER_NUMBER")
    if number:
        assert re.fullmatch(r"\+\d{10,15}", number), "TRANSFER_NUMBER must look like +91XXXXXXXXXX"
        tools.append({
            "name": "transfer_call", "key": "transfer_call",
            "description": "Transfer to a human at Bajaj Finance. Use for a dispute, 'I already paid', job loss or hardship, cannot pay by 4 January, a failed tool, or when the person asks for a human.",
            "pre_call_message": {"en": "I am connecting you to a person now. Please stay on the line.",
                                 "hi": "मैं आपको हमारे साथी से जोड़ रही हूँ। कृपया लाइन पर रहें।"},
            "parameters": {"type": "object", "properties": {"call_sid": {"type": "string", "description": "unique call id"}}, "required": ["call_sid"]},
        })
        params["transfer_call"] = {"method": "POST", "url": None, "api_token": None,
                                   "param": json.dumps({"call_transfer_number": number, "call_sid": "%(call_sid)s"})}

    def synth(lang):
        return {"provider": "sarvam", "stream": True, "buffer_size": 250, "audio_format": "wav",
                "provider_config": {**VOICE, "voice": VOICE["voice_id"].title(), "language": lang},
                "fallbacks": [{"provider": "azuretts", "provider_config": {"voice": BACKUP_VOICE[lang][0], "model": "neural", "language": BACKUP_VOICE[lang][1]}}]}

    stt_en = {"provider": "deepgram", "model": "nova-3", "language": "en", "stream": True, "encoding": "linear16",
              "sampling_rate": 16000, "endpointing": 300, "keywords": "Bajaj Finance,EMI,loan ID,LN",
              "fallbacks": [{"provider": "sarvam", "model": "saaras:v4"}]}
    stt_hi = {"provider": "sarvam", "model": "saaras:v4", "language": "hi", "fallbacks": [{"provider": "deepgram", "model": "nova-3"}]}
    return {
        "agent_config": {
            "agent_name": "Bajaj EMI Reminder" + (" - WRONG KEY TEST" if broken else ""),
            "agent_welcome_message": WELCOME["en"],
            "agent_type": "other",
            "call_summary_enabled": True,
            "calling_guardrails": {"call_start_hour": 8, "call_end_hour": 19},
            "tasks": [{
                "task_type": "conversation",
                "toolchain": {"execution": "sequential", "pipelines": [["transcriber", "llm", "synthesizer"]]},
                "tools_config": {
                    "llm_agent": {"agent_type": "simple_llm_agent", "agent_flow_type": "streaming",
                                  "llm_config": {"provider": "openai", "model": "gpt-5.4-mini", "temperature": 1, "max_tokens": 600, "reasoning_effort": "low",
                                                 "fallbacks": [{"provider": "bedrock", "model": "bedrock/gpt-5.6-luna"}]}},
                    "transcriber": stt_en,
                    "synthesizer": synth("en"),
                    "input": {"provider": "plivo", "format": "wav"},
                    "output": {"provider": "plivo", "format": "wav"},
                    "api_tools": {"tools": tools, "tools_params": params},
                    "multilingual_config": {
                        "enabled": True, "active_language": "en", "language_switch_trigger": "requested_or_auto_detected",
                        "languages": {
                            "en": {"synthesizer": synth("en"), "system_prompt": prompt + ENGLISH, "agent_name": "Asha", "welcome_message": WELCOME["en"]},
                            "hi": {"transcriber": stt_hi, "synthesizer": synth("hi"), "system_prompt": prompt + HINDI, "agent_name": "आशा", "welcome_message": WELCOME["hi"]},
                        }},
                },
                "task_config": {"hangup_after_LLMCall": True, "call_cancellation_prompt": HANGUP, "interruptible_hangup_message": True,
                                "incremental_delay": 900,   # what Bolna stores by default; 400 was tried and was not clearly faster
                                "hangup_after_silence": 25, "call_terminate": 420, "number_of_words_for_interruption": 2,
                                "check_if_user_online": True, "trigger_user_online_message_after": 10,
                                "check_user_online_message": {"en": "Are you still there?", "hi": "क्या आप लाइन पर हैं?"},
                                "noise_cancellation_level": 80},
            }],
        },
        "agent_prompts": {"task_1": {"system_prompt": prompt + ENGLISH}},
    }


def call(method, path, body=None, account="BOLNA_API_KEY"):
    key = env(account)
    assert key, f"{account} is not in .env.txt"
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "bolna-setup"})
    try:
        with urllib.request.urlopen(req, timeout=40, context=SSL) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        out = e.read().decode(errors="replace")
        for secret in (key, class_key()):
            out = out.replace(secret, "<hidden>")
        sys.exit(f"{method} {path} -> HTTP {e.code}: {out[:1500]}")


def add_extractions(agent_id, account="BOLNA_API_KEY"):
    print(call("POST", "/dispositions/bulk", {"agent_id": agent_id, "dispositions": [
        {"name": n, "question": q, "category": "EMI call", "model": "gpt-5.4-mini", "is_subjective": True, "subjective_type": kind}
        for n, kind, q in EXTRACTIONS]}, account))


def show_run(run_id):
    """Print a call with secrets masked."""
    def clean(o, n=400):
        s = o if isinstance(o, str) else json.dumps(o, ensure_ascii=False)
        for secret in (env("BOLNA_API_KEY"), class_key()):
            s = s.replace(secret, "<hidden>")
        return " ".join(s.split())[:n]
    r = call("GET", f"/executions/{run_id}")
    print("status", r.get("status"), "| cost (cents)", r.get("total_cost"), "| seconds", r.get("conversation_time"))
    for x in call("GET", f"/executions/{run_id}/log").get("data", []):
        if x.get("component") not in ("webhook", "synthesizer"):
            print(str(x.get("created_at"))[11:23], x.get("component"), x.get("type"), clean(x.get("data") or ""))
    lat = r.get("latency_data") or {}
    for part, field in (("transcriber", "turns"), ("llm", "turns"), ("synthesizer", "turns")):
        print("latency", part, clean((lat.get(part) or {}).get(field) or [], 900))
    print("extracted", clean(r.get("extracted_data") or {}, 900))


def agent_file(broken):
    return ROOT / ("agent_id_broken.txt" if broken else "agent_id.txt")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, broken = (sys.argv[1:] or ["check"])[0], "--broken" in sys.argv
    f = agent_file(broken)
    if cmd == "check":
        c = build(broken)
        t = c["agent_config"]["tasks"][0]["tools_config"]["api_tools"]["tools"]
        print("tools:", [x["name"] for x in t], "| prompt words:", len((ROOT / "prompt.md").read_text(encoding="utf-8").split()))
    elif cmd == "voices":
        print(json.dumps(call("GET", "/api/v1/voice-config/tts?language=hi"), indent=1)[:4000])
    elif cmd == "push":
        if f.exists():
            print(call("PUT", f"/v2/agent/{f.read_text().strip()}", build(broken)))
        else:
            r = call("POST", "/v2/agent", build(broken))
            f.write_text(r["agent_id"])
            add_extractions(r["agent_id"])
            print(r)
    elif cmd == "runs":
        r = call("GET", f"/v2/agent/{f.read_text().strip()}/executions?page_size=20")
        for x in r.get("data", r):
            print(x["id"], x.get("status"), x.get("conversation_time"), x.get("created_at"))
    elif cmd == "run":
        show_run(sys.argv[2])
    else:
        sys.exit(__doc__)
