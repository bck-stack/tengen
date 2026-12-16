"""Play a few moves against the on-chain engine in r/tengen/v3/dojo on Onyx and log gas.

Usage: python scripts/dojo_try.py <key-name> <coord> [<coord> ...]   ("new" starts a game, "resign" resigns)
The key password comes from tengen/.env (GNO_KEY_PASSWORD, or the name in GNO_PW_VAR); it is never printed.
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = "https://rpc.onyx.testnets.gno.land:443"
# DOJO_PKG picks the dojo; the second one (dojo/v2) runs engine/v2.
PKG = os.environ.get("DOJO_PKG", "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo")
PW = next(l.split("=", 1)[1].strip() for l in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if l.startswith(os.environ.get("GNO_PW_VAR", "GNO_KEY_PASSWORD") + "="))
LOG = ROOT / "docs" / "dojo-log.json"


def call(key, func, *args, gas=200_000_000):
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", PKG, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += ["-gas-fee", f"{gas // 1000 + 1}ugnot", "-gas-wanted", str(gas), "-max-deposit", "20000000ugnot",
            "-insecure-password-stdin", "-broadcast", "-chainid", "onyx-1", "-remote", REMOTE, key]
    out = subprocess.run(cmd, input=(PW + "\n").encode(), capture_output=True, timeout=300)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(PW, "***")
    used = re.search(r"GAS USED:\s+(\d+)", text)
    tx = re.search(r"TX HASH:[ \t]+(\S+)", text)
    data = re.search(r"\(\"?(.*?)\"? (?:string|int)\)", text)
    return {"func": func, "args": list(args), "ok": "OK!" in text, "gas_used": int(used.group(1)) if used else None,
            "tx": tx.group(1) if tx else None, "result": data.group(1) if data else None, "tail": None if "OK!" in text else text[-400:]}


def main():
    key = sys.argv[1]
    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    gid = None
    for a in sys.argv[2:]:
        if a == "new":
            r = call(key, "NewGame", "black")
            gid = int(r["result"]) if r["ok"] else None
        elif a == "resign":
            r = call(key, "Resign", gid)
        else:
            if gid is None:
                gid = int(a); continue
            r = call(key, "Play", gid, a)
        r["game"] = gid
        r["pkg"] = PKG
        print(json.dumps(r), flush=True)
        log.append(r)
        LOG.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        if not r["ok"]:
            break


if __name__ == "__main__":
    main()
