"""Build paste/*.json (gitignored) from tools/*.json by filling in the class key from pack.txt.

python scripts/make_paste.py         tool JSON as in the pack
python scripts/make_paste.py soft    adds X-Mesa-Soft-Errors, so errors arrive as HTTP 200
"""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
keys = set(re.findall(r"mesa-s1-[A-Za-z0-9]+", (root / "pack.txt").read_text(encoding="utf-8")))
assert len(keys) == 1, "expected exactly one class key in pack.txt"
key = keys.pop()
(root / "paste").mkdir(exist_ok=True)
for src in sorted((root / "tools").glob("*.json")):
    tool = json.loads(src.read_text(encoding="utf-8"))
    v = tool["value"]
    names = set(tool["parameters"]["properties"])
    assert names == set(v["param"]) == set(tool["parameters"]["required"]), src.name
    assert all(v["param"][n] == f"%({n})s" for n in names), src.name
    assert v["api_token"] == "Bearer <CLASS_KEY>", src.name
    v["api_token"] = f"Bearer {key}"
    if "soft" in sys.argv:
        v["headers"]["X-Mesa-Soft-Errors"] = "1"
    (root / "paste" / src.name).write_text(json.dumps(tool, indent=2), encoding="utf-8")
    print("ok", src.name)
