"""Deploy Tengen v3 to the Onyx testnet: p/kifu, r/tengen/v3, r/tengen/v3/daily, r/tengen/v3/cup.

Each package is simulated first; the broadcast then uses the simulated gas plus a margin.
The key password is read from tengen/.env (GNO_KEY_PASSWORD) and passed on stdin; it is
never printed. Results are appended to docs/testnet-v3-log.json.

Usage: python scripts/deploy_v3.py [package ...]   (default: all, in order)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = os.environ.get("GNO_REMOTE", "https://rpc.onyx-1.gno.aviaone.com:443")
CHAIN = "onyx-1"
OWNER = "g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl"
KEY = "tengen_deployer"
PACKAGES = {
    "kifu": (f"gno.land/p/{OWNER}/kifu", "p/kifu"),
    "tengen": (f"gno.land/r/{OWNER}/tengen/v3", "r/tengen"),
    "daily": (f"gno.land/r/{OWNER}/tengen/v3/daily", "r/daily"),
    "cup": (f"gno.land/r/{OWNER}/tengen/v3/cup", "r/cup"),
    "engine": (f"gno.land/p/{OWNER}/engine", "p/engine"),
    "dojo": (f"gno.land/r/{OWNER}/tengen/v3/dojo", "r/dojo"),
    # 10 Dec: the same engine, a third of the gas (one pass over the groups); the dojo that uses it.
    "engine2": (f"gno.land/p/{OWNER}/engine/v2", "p/engine"),
    "dojo2": (f"gno.land/r/{OWNER}/tengen/v3/dojo/v2", "r/dojo"),
    "bot": (f"gno.land/p/{OWNER}/bot", "p/bot"),
    "arena": (f"gno.land/r/{OWNER}/tengen/v3/arena", "r/arena"),
    "samplebot": (f"gno.land/r/{OWNER}/tengen/v3/samplebot", "r/samplebot"),
    # 16 Dec: getters return values and copies, so no other realm can write to a game or a match.
    "dojo3": (f"gno.land/r/{OWNER}/tengen/v3/dojo/v3", "r/dojo"),
    "arena2": (f"gno.land/r/{OWNER}/tengen/v3/arena/v2", "r/arena"),
    "samplebot2": (f"gno.land/r/{OWNER}/tengen/v3/samplebot/v2", "r/samplebot"),
    "dojo4": (f"gno.land/r/{OWNER}/tengen/v3/dojo/v4", "r/dojo"),
}
LOG_PATH = ROOT / "docs" / "testnet-v3-log.json"


def password() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("GNO_KEY_PASSWORD="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GNO_KEY_PASSWORD missing in tengen/.env")


PW = password()


def addpkg(pkgpath: str, pkgdir: str, *, simulate: bool, gas: int) -> str:
    cmd = [GNOKEY, "maketx", "addpkg", "-pkgpath", pkgpath, "-pkgdir", str(ROOT / pkgdir),
           "-gas-fee", f"{gas // 1000 + 1}ugnot", "-gas-wanted", str(gas), "-max-deposit", "60000000ugnot",
           "-insecure-password-stdin", "-broadcast", "-chainid", CHAIN, "-remote", REMOTE]
    if simulate:
        cmd += ["-simulate", "only"]
    cmd.append(KEY)
    out = subprocess.run(cmd, input=(PW + "\n").encode(), capture_output=True, timeout=600)
    return (out.stdout + out.stderr).decode("utf-8", "replace").replace(PW, "***")


def main() -> None:
    names = sys.argv[1:] or list(PACKAGES)
    log = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []
    for name in names:
        pkgpath, pkgdir = PACKAGES[name]
        sim = addpkg(pkgpath, pkgdir, simulate=True, gas=900_000_000)
        used = re.search(r"GAS USED:\s+(\d+)", sim)
        storage = re.search(r"STORAGE DELTA:\s+(\d+)", sim)
        if not used:
            raise SystemExit(f"{name}: simulation failed:\n{sim[-1500:]}")
        gas = int(int(used.group(1)) * 1.2)
        print(f"{name}: simulated gas {used.group(1)}, storage {storage.group(1) if storage else '?'} bytes; broadcasting with {gas}", flush=True)
        text = addpkg(pkgpath, pkgdir, simulate=False, gas=gas)
        tx = re.search(r"TX HASH:\s+(\S+)", text)
        height = re.search(r"HEIGHT:\s+(\d+)", text)
        ok = "OK!" in text
        entry = {"package": pkgpath, "ok": ok, "tx_hash": tx.group(1) if tx else None,
                 "height": int(height.group(1)) if height else None, "gas_wanted": gas,
                 "gas_used_simulated": int(used.group(1))}
        log.append(entry)
        LOG_PATH.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(entry), flush=True)
        if not ok:
            raise SystemExit(f"{name}: broadcast failed:\n{text[-1500:]}")


if __name__ == "__main__":
    main()
