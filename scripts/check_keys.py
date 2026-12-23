"""Stop a push if a real key, a key-shaped string or a phone number is anywhere in the git history.
Run: python scripts/check_keys.py"""
import re
import subprocess
import sys

import bolna

hist = subprocess.run(["git", "log", "--all", "-p", "--format=%H%n%B"], capture_output=True).stdout.decode("utf-8", "replace")
real = {"Bolna key": bolna.env("BOLNA_API_KEY"), "class key": bolna.class_key(), "Mesa Bolna key": bolna.env("MESA_BOLNA_API_KEY"), "transfer number": bolna.env("TRANSFER_NUMBER")}
assert real["Bolna key"] and real["class key"], "could not load both keys, so nothing was checked"
bad = [n for n, k in real.items() if k and k in hist]
bad += [m[:7] + "..." for m in re.findall(r"(?:mesa-s1-|bn-|sk-|gh[po]_)[A-Za-z0-9]{12,}|\+91\d{10}", hist)]
print("checked", [n for n, k in real.items() if k], "| found:", bad or "nothing")
sys.exit(bool(bad))
