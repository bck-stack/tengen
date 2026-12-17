"""Register the external sample bot and run live Bot Arena matches on Onyx.

Usage:
  python scripts/arena_try.py register
  python scripts/arena_try.py match <blackID> <whiteID> [plies_per_call]

The key password is read from tengen/.env (GNO_KEY_PASSWORD) and never printed.
All transactions are appended to docs/arena-log.json.
Mainnet: GNO_REMOTE=https://rpc.gno.land:443 GNO_CHAIN=gnoland-1 ARENA_LOG=docs/arena-mainnet-log.json
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = os.environ.get("GNO_REMOTE", "https://rpc.onyx-1.gno.aviaone.com:443")
CHAIN = os.environ.get("GNO_CHAIN", "onyx-1")
OWNER = "g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl"
KEY = os.environ.get("GNO_KEY", "tengen_deployer")
ARENA_PKG = f"gno.land/r/{OWNER}/tengen/v3/arena/v2"
SAMPLE_PKG = f"gno.land/r/{OWNER}/tengen/v3/samplebot/v2"
LOG_PATH = Path(os.environ.get("ARENA_LOG", ROOT / "docs" / "arena-log.json"))


def _load_password() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("GNO_KEY_PASSWORD="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GNO_KEY_PASSWORD missing in tengen/.env")


PW = _load_password()


def _b64_to_hex(b64: str | None) -> str | None:
    if not b64:
        return None
    try:
        return base64.b64decode(b64).hex().upper()
    except Exception:
        return None


def call(pkg: str, func: str, *args: object, gas: int = 180_000_000) -> dict:
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", pkg, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += [
        "-gas-fee", f"{gas // 1000 + 1}ugnot",
        "-gas-wanted", str(gas),
        "-max-deposit", "20000000ugnot",
        "-insecure-password-stdin",
        "-broadcast",
        "-chainid", CHAIN,
        "-remote", REMOTE,
        KEY,
    ]
    out = subprocess.run(cmd, input=(PW + "\n").encode(), capture_output=True, timeout=300)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(PW, "***")
    used = re.search(r"GAS USED:\s+(\d+)", text)
    tx = re.search(r"TX HASH:[ \t]+([A-Za-z0-9+/=]{20,})", text)
    height = re.search(r"HEIGHT:\s+(\d+)", text)
    data = re.search(r'\("?(.*?)"? (?:string|int)\)', text)
    ok = "OK!" in text
    tx_b64 = tx.group(1) if tx else None
    return {
        "pkg": pkg,
        "func": func,
        "args": [str(a) for a in args],
        "ok": ok,
        "height": int(height.group(1)) if height else None,
        "gas_used": int(used.group(1)) if used else None,
        "tx": tx_b64,
        "tx_hex": _b64_to_hex(tx_b64),
        "result": data.group(1) if data else None,
        "tail": None if ok else text[-400:],
    }


def append_log(entry: dict) -> None:
    log = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []
    log.append(entry)
    LOG_PATH.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    mode = sys.argv[1]
    if mode == "register":
        r = call(SAMPLE_PKG, "Register", gas=50_000_000)
        append_log(r)
        print(json.dumps(r), flush=True)
        if not r["ok"]:
            sys.exit(1)
        return

    if mode == "resume":
        mid = int(sys.argv[2])
        plies = int(sys.argv[3]) if len(sys.argv) > 3 else 4
        step_gas = int(sys.argv[4]) if len(sys.argv) > 4 else max(200_000_000, plies * 60_000_000)
        for _ in range(45):
            step = call(ARENA_PKG, "StepMatch", mid, plies, gas=step_gas)
            step["match_id"] = mid
            append_log(step)
            print(json.dumps(step), flush=True)
            if not step["ok"]:
                sys.exit(1)
            res = step.get("result") or ""
            if not res.startswith("stepped "):
                print(f"MATCH #{mid} FINISHED: {res}", flush=True)
                return
        raise SystemExit(f"Match #{mid} did not finish within step cap")

    if mode == "match":
        black = sys.argv[2]
        white = sys.argv[3]
        plies = int(sys.argv[4]) if len(sys.argv) > 4 else 6
        start = call(ARENA_PKG, "StartMatch", black, white, gas=50_000_000)
        append_log(start)
        print(json.dumps(start), flush=True)
        if not start["ok"] or not start["result"]:
            sys.exit(1)
        mid = int(start["result"])
        step_gas = max(120_000_000, plies * 30_000_000)
        for _ in range(45):
            step = call(ARENA_PKG, "StepMatch", mid, plies, gas=step_gas)
            step["match_id"] = mid
            append_log(step)
            print(json.dumps(step), flush=True)
            if not step["ok"]:
                sys.exit(1)
            res = step.get("result") or ""
            if not res.startswith("stepped "):
                print(f"MATCH #{mid} FINISHED: {res}", flush=True)
                return
        raise SystemExit(f"Match #{mid} did not finish within step cap")

    raise SystemExit(f"Unknown mode: {mode}")


if __name__ == "__main__":
    main()
