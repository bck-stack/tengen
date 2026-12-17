"""Deploy Tengen to Gno.land mainnet (gnoland-1), in dependency order.

Mainnet parks a new package until the approver enables it, about 920 blocks (one hour) after it was sent
and after every package it imports is live, so packages are sent together and then watched. The storage
deposit is taken when a package is enabled, not when it is sent, so `wait` only sends what the balance can
still pay for once everything already parked is enabled: the game itself first, then the rest.
Each package is simulated first; the broadcast uses the simulated gas plus a margin. The key password is
read from tengen/.env (GNO_KEY_PASSWORD) and passed on stdin; it is never printed.
Results are written to docs/mainnet-log.json. Running the script again skips what is already on chain.

Usage: python scripts/deploy_mainnet.py wait           send the packages as the balance allows, game first
       python scripts/deploy_mainnet.py send           send every package that is not on chain yet
       python scripts/deploy_mainnet.py live [name]    wait until the package (default: all) is live
       python scripts/deploy_mainnet.py status
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = os.environ.get("GNO_REMOTE", "https://rpc.gno.land:443")
CHAIN = os.environ.get("GNO_CHAIN", "gnoland-1")
OWNER = "g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl"
KEY = "tengen_deployer"
PACKAGES = {  # dependency order, the game itself first; GNOT is the deposit measured on a local node
    "goban": (f"gno.land/p/{OWNER}/goban", "p/goban", 7.77),
    "kifu": (f"gno.land/p/{OWNER}/kifu", "p/kifu", 25.48),
    "tengen": (f"gno.land/r/{OWNER}/tengen/v3", "r/tengen", 8.43),
    "engine": (f"gno.land/p/{OWNER}/engine/v2", "p/engine", 1.39),
    "dojo": (f"gno.land/r/{OWNER}/tengen/v3/dojo/v4", "r/dojo", 2.34),
    "daily": (f"gno.land/r/{OWNER}/tengen/v3/daily", "r/daily", 4.40),
    "bot": (f"gno.land/p/{OWNER}/bot", "p/bot", 1.87),
    "arena": (f"gno.land/r/{OWNER}/tengen/v3/arena/v2", "r/arena", 4.54),
    "cup": (f"gno.land/r/{OWNER}/tengen/v3/cup", "r/cup", 3.91),
    "samplebot": (f"gno.land/r/{OWNER}/tengen/v3/samplebot/v2", "r/samplebot", 0.82),
}
GAME = ("goban", "kifu", "tengen")
MARGIN = 2.0  # GNOT kept for gas and for a deposit slightly above the measured one
LOG_PATH = Path(os.environ.get("GNO_LOG", ROOT / "docs" / "mainnet-log.json"))


def password() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("GNO_KEY_PASSWORD="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GNO_KEY_PASSWORD missing in tengen/.env")


PW = password()
OFFLINE = ("unable to send request", "dial tcp", "no such host", "getaddrinfow", "EOF", "connection reset",
           "timeout", "502 Bad Gateway", "503 Service", "504 Gateway")


def offline(out: str) -> bool:
    """True when the node could not be reached, as opposed to the chain refusing the request."""
    return any(sign in out for sign in OFFLINE)


def run(cmd: list[str], *, stdin: bytes | None = None, timeout: int = 60) -> str:
    try:
        r = subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout: no answer from the node"
    return (r.stdout + r.stderr).decode("utf-8", "replace")


def query(path: str, data: str = "") -> str:
    cmd = [GNOKEY, "query", path, "-remote", REMOTE] + (["-data", data] if data else [])
    tries = 0
    while tries < 5:
        out = run(cmd)
        if "data:" in out:
            return out.split("data:", 1)[1].strip()
        if "--= Error" in out and "InvalidPackage" in out:
            return ""
        if offline(out):  # a dropped connection must not end a run that waits for hours
            print(f"{datetime.now(timezone.utc):%H:%M:%S} UTC node unreachable, retrying", flush=True)
            time.sleep(15)
            continue
        tries += 1
        time.sleep(3)
    raise RuntimeError(f"query {path} {data} failed: {out[:300]}")


def balance() -> int:
    m = re.search(r"(\d+)ugnot", query(f"bank/balances/{OWNER}"))
    return int(m.group(1)) if m else 0


def sequence() -> int:
    m = re.search(r'"sequence": "(\d+)"', query(f"auth/accounts/{OWNER}"))
    return int(m.group(1)) if m else 0


def status(path: str) -> str:
    m = re.search(r'"status":"(\w+)"', query("vm/qpkgmeta_json", path))
    return m.group(1) if m else "absent"


def addpkg(path: str, folder: str, *, simulate: bool, gas: int) -> str:
    m = re.search(r'"gas": "(\d+)",\s*"price": "(\d+)ugnot"', query("auth/gasprice"))
    if not m:
        raise SystemExit("cannot read the gas price")
    fee = gas * int(m.group(2)) // int(m.group(1)) + 1
    cmd = [GNOKEY, "maketx", "addpkg", "-pkgpath", path, "-pkgdir", str(ROOT / folder),
           "-gas-fee", f"{fee}ugnot", "-gas-wanted", str(gas), "-max-deposit", "40000000ugnot",
           "-insecure-password-stdin", "-broadcast", "-chainid", CHAIN, "-remote", REMOTE]
    if simulate:
        cmd += ["-simulate", "only"]
    return run(cmd + [KEY], stdin=(PW + "\n").encode(), timeout=600).replace(PW, "***")


def affordable(balance_gnot: float, now: dict[str, str]) -> list[str]:
    """Absent packages the balance covers after every parked one is enabled, stopping at the first it does not."""
    free = balance_gnot - MARGIN - sum(PACKAGES[n][2] for n, s in now.items() if s not in ("live", "absent"))
    names: list[str] = []
    for name, (_, _, cost) in PACKAGES.items():
        if now[name] != "absent":
            continue
        if cost > free:
            break
        free -= cost
        names.append(name)
    game_left = [n for n in GAME if now[n] == "absent"]
    return names if all(n in names for n in game_left) else []


def send_as_affordable() -> None:
    while True:
        now = {name: status(path) for name, (path, _, _) in PACKAGES.items()}
        if "absent" not in now.values():
            return
        names = affordable(balance() / 1e6, now)
        if names:
            print(f"balance {balance() / 1e6:.2f} GNOT, sending {', '.join(names)}", flush=True)
            send(names)
        else:
            time.sleep(20)


def send(names: list[str] | None = None) -> None:
    log = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []
    for name in names or PACKAGES:
        path, folder, _ = PACKAGES[name]
        now = status(path)
        if now != "absent":
            print(f"{name}: already on chain ({now})", flush=True)
            continue
        while offline(sim := addpkg(path, folder, simulate=True, gas=900_000_000)):
            time.sleep(15)
        used = re.search(r"GAS USED:\s+(\d+)", sim)
        storage = re.search(r"STORAGE DELTA:\s+(\d+)", sim)
        if "OK!" not in sim or not used:
            raise SystemExit(f"{name}: simulation failed, nothing was sent:\n{sim[:1500]}")
        gas = int(int(used.group(1)) * 1.25)
        before = sequence()
        text = addpkg(path, folder, simulate=False, gas=gas)
        while "OK!" not in text and offline(text):  # sent or not? ask the chain before sending again
            time.sleep(20)
            if status(path) != "absent":
                text += "\nOK! (found on chain after a dropped connection)"
                break
            text = addpkg(path, folder, simulate=False, gas=gas)
        tx = re.search(r"TX HASH:[ \t]+(\S+)", text)
        height = re.search(r"HEIGHT:\s+(\d+)", text)
        ok = "OK!" in text
        entry = {"name": name, "package": path, "ok": ok, "tx_hash": tx.group(1) if tx else None,
                 "height": int(height.group(1)) if height else None, "gas_used": int(used.group(1)),
                 "storage_bytes": int(storage.group(1)) if storage else None,
                 "sent": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        log.append(entry)
        LOG_PATH.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(entry), flush=True)
        if not ok:
            raise SystemExit(f"{name}: broadcast failed:\n{text[:1500]}")
        for _ in range(60):  # the next transaction needs the new account sequence
            if sequence() > before:
                break
            time.sleep(2)
    print(f"packages sent; balance {balance() / 1e6:.2f} GNOT", flush=True)


def live(names: list[str]) -> None:
    waiting = list(names)
    while waiting:
        for name in list(waiting):
            if status(PACKAGES[name][0]) == "live":
                waiting.remove(name)
                print(f"{datetime.now(timezone.utc):%H:%M:%S} UTC {name} is live", flush=True)
        if waiting:
            time.sleep(30)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    if mode == "wait":
        send_as_affordable()
    elif mode == "send":
        send()
    elif mode == "live":
        live(sys.argv[2:] or list(PACKAGES))
    elif mode == "status":
        print(f"balance {balance() / 1e6:.2f} GNOT")
        for name, (path, _, _) in PACKAGES.items():
            print(f"{name:10} {status(path)}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
