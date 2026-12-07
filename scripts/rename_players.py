"""Set display names that gnoweb shows without backslashes.

The v3 realm escapes a player's name twice on gnoweb pages (displayName() runs
sanitize.InlineText and md.Link runs it again), so ". ( ) - _" show up as "\\." "\\(" and so on.
The deployed realm cannot change; names made of letters, digits and spaces render cleanly.
Run once per key: python scripts/rename_players.py
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = "https://rpc.onyx.testnets.gno.land:443"
CHAIN = "onyx-1"
REALM = "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3"

RENAMES = [
    ("tengen_ai1", "GNO_AI1_PASSWORD", "Gemini Flash Lite AI"),
    ("tengen_ai2", "GNO_AI2_PASSWORD", "DeepSeek V4 Flash AI"),
    ("tengen_deployer", "GNO_KEY_PASSWORD", "Tengen maintainer"),
]


def env_value(name: str) -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    raise SystemExit(f"{name} missing in .env")


for key, pw_var, name in RENAMES:
    assert re.fullmatch(r"[A-Za-z0-9 ]{2,32}", name), name
    pw = env_value(pw_var)
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", REALM, "-func", "SetName", "-args", name,
           "-gas-fee", "10001ugnot", "-gas-wanted", "10000000", "-insecure-password-stdin",
           "-broadcast", "-chainid", CHAIN, "-remote", REMOTE, key]
    out = subprocess.run(cmd, input=(pw + "\n").encode(), capture_output=True, timeout=180)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(pw, "***")
    ok = "OK!" in text
    tx = re.search(r"TX HASH:\s+(\S+)", text)
    print(key, "->", name, "OK" if ok else "FAILED", tx.group(1) if tx else text[-300:])
