"""Tengen house bot: accepts open challenges and plays them with GNU Go, around the clock.

Every POLL_SECONDS it reads the realm over RPC (no key needed), then sends at most one
transaction per game with its own gnokey key:
  - an open challenge to anyone (or to the bot)  -> AcceptChallenge
  - an active game where it is the bot's turn     -> GNU Go's move (PlayMove / Pass / Resign)
  - a game in scoring                             -> confirm the shown dead-stone revision when
                                                     its projected score agrees with GNU Go's
                                                     count, otherwise dispute and play on

Configuration comes from the environment (see housebot.env.example). Failures are reported
to Sentry when SENTRY_DSN is set. Only the Python standard library is required.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request

RPC = os.environ.get("TENGEN_RPC", "https://rpc.onyx.testnets.gno.land:443")
CHAIN = os.environ.get("TENGEN_CHAIN", "onyx-1")
REALM = os.environ.get("TENGEN_REALM", "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2")
GNOKEY = os.environ.get("GNOKEY_BIN", "gnokey")
KEY = os.environ.get("BOT_KEY_NAME", "tengen_bot")
BOT_ADDR = os.environ.get("BOT_ADDRESS", "")
PASSWORD = os.environ.get("BOT_KEY_PASSWORD", "")
GNUGO = os.environ.get("GNUGO_BIN", "gnugo")
LEVEL = os.environ.get("GNUGO_LEVEL", "8")
POLL_SECONDS = float(os.environ.get("POLL_SECONDS", "10"))
SCAN_BACK = int(os.environ.get("SCAN_BACK", "60"))
COLS = "ABCDEFGHJKLMNOPQRST"

try:  # optional
    import sentry_sdk

    if os.environ.get("SENTRY_DSN"):
        sentry_sdk.init(dsn=os.environ["SENTRY_DSN"], environment=os.environ.get("SENTRY_ENVIRONMENT", "onyx"),
                        send_default_pii=False)
    else:
        sentry_sdk = None  # type: ignore[assignment]
except ImportError:  # pragma: no cover
    sentry_sdk = None  # type: ignore[assignment]


def log(msg: str) -> None:
    print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), msg, flush=True)


def report(problem: str, exc: BaseException | None = None) -> None:
    log("PROBLEM " + problem)
    if sentry_sdk is None:
        return
    with sentry_sdk.new_scope() as scope:
        scope.set_tag("component", "housebot")
        if exc is not None:
            sentry_sdk.capture_exception(exc)
        else:
            sentry_sdk.capture_message(problem, level="error")


def abci(path: str, data: str) -> str:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "abci_query",
                       "params": {"path": path, "data": __import__("base64").b64encode(data.encode()).decode()}})
    req = urllib.request.Request(RPC, data=body.encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["result"]["response"]["ResponseBase"]
    if res.get("Error"):
        raise RuntimeError(f"{path} {data}: {res.get('Log', '')[:200]}")
    import base64

    return base64.b64decode(res.get("Data") or b"").decode("utf-8", "replace")


def qeval(expr: str) -> str:
    return abci("vm/qeval", f"{REALM}.{expr}")


def qrender(path: str) -> str:
    return abci("vm/qrender", f"{REALM}:{path}")


def split_fields(raw: str) -> list[str]:
    m = re.match(r"^\(struct\{(.*)\}\s+\S+\)\s*$", raw.strip(), re.S)
    if not m:
        return []
    body, out, depth, cur, in_str, esc = m.group(1), [], 0, 0, False, False
    for i, ch in enumerate(body):
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch in "({":
            depth += 1
        elif ch in ")}":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append(body[cur:i].strip())
            cur = i + 1
    out.append(body[cur:].strip())
    return out


def val(tok: str) -> str:
    m = re.match(r'^\("?(.*?)"?\s+[^\s)]+\)$', tok)
    return m.group(1) if m else ""


def get_game(gid: int) -> dict:
    f = split_fields(qeval(f"GetGame({gid})"))
    if len(f) < 26:
        raise RuntimeError(f"GetGame({gid}) unreadable")
    return {
        "id": gid, "creator": val(f[1]), "opponent": val(f[2]), "black": val(f[3]), "white": val(f[4]),
        "size": int(val(f[6]) or 9), "komi_tenths": int(val(f[7]) or 75), "status": val(f[12]), "turn": val(f[13]),
        "moves": int(val(f[14]) or 0), "agreed_black": val(f[19]) == "true", "agreed_white": val(f[20]) == "true",
        "revision": int(val(f[21]) or 0),
    }


def sgf_moves(gid: int, size: int) -> list[tuple[str, str]]:
    raw = qeval(f"GetGameSGF({gid})")
    m = re.search(r'\("(.*)" string\)', raw, re.S)
    sgf = m.group(1) if m else ""
    out = []
    for color, pt in re.findall(r";([BW])\[([a-s]{0,2})\]", sgf):
        out.append((color, "pass" if not pt else f"{COLS[ord(pt[0]) - 97]}{size - (ord(pt[1]) - 97)}"))
    return out


def gnugo(game: dict, commands: list[str]) -> list[str]:
    script = [f"boardsize {game['size']}", "clear_board", f"komi {game['komi_tenths'] / 10}"]
    for color, mv in sgf_moves(game["id"], game["size"]):
        script.append(f"play {color} {mv}")
    script += commands + ["quit"]
    out = subprocess.run([GNUGO, "--mode", "gtp", "--chinese-rules", "--level", LEVEL],
                         input="\n".join(script) + "\n", capture_output=True, text=True, timeout=120)
    answers = [a.strip() for a in out.stdout.split("\n\n") if a.strip()]
    errors = [a for a in answers if a.startswith("?")]
    if errors:
        raise RuntimeError(f"gnugo refused: {errors[0]}")
    return [a.lstrip("= ").strip() for a in answers[-(len(commands) + 1):-1]]


def send(func: str, args: list) -> bool:
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", REALM, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += ["-gas-fee", "120000ugnot", "-gas-wanted", "120000000", "-insecure-password-stdin",
            "-broadcast", "-chainid", CHAIN, "-remote", RPC, KEY]
    out = subprocess.run(cmd, input=(PASSWORD + "\n").encode(), capture_output=True, timeout=180)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(PASSWORD, "***") if PASSWORD else ""
    if "OK!" in text:
        log(f"sent {func} {args} {re.search(r'HEIGHT:\s+(\d+)', text).group(1)}")
        return True
    reason = re.search(r"(tengen: [^\n]+)", text)
    # A lagging RPC node can still see the previous turn; the next tick tries again.
    if reason and ("not your turn" in reason.group(1) or "not active" in reason.group(1)):
        log(f"skip {func} {args}: {reason.group(1)}")
        return False
    report(f"{func} {args} failed: {(reason.group(1) if reason else text[-300:])}")
    return False


def my_color(game: dict) -> str | None:
    if game["black"] == BOT_ADDR:
        return "B"
    if game["white"] == BOT_ADDR:
        return "W"
    return None


def handle(game: dict) -> None:
    status = game["status"]
    if status == "Open":
        if game["creator"] != BOT_ADDR and game["opponent"] in ("", BOT_ADDR):
            send("AcceptChallenge", [game["id"]])
        return
    color = my_color(game)
    if color is None:
        return
    if status == "Active" and game["turn"][:1] == color:
        move = gnugo(game, [f"genmove {color}"])[0].upper()
        if move == "RESIGN":
            send("Resign", [game["id"]])
        elif move == "PASS":
            send("Pass", [game["id"]])
        else:
            send("PlayMove", [game["id"], move])
    elif status == "Scoring":
        mine_agreed = game["agreed_black"] if color == "B" else game["agreed_white"]
        if mine_agreed:
            return
        page = qrender(f"game/{game['id']}")
        shown = re.search(r"Projected Chinese Score:\*\*\s+\*\*([BW]\+[\d.]+|Draw|Jigo)", page)
        engine = gnugo(game, ["final_score"])[0]
        if shown and engine and shown.group(1)[0] == engine[0]:
            send("ConfirmDeadStones", [game["id"], game["revision"]])
        else:
            log(f"game {game['id']}: page says {shown.group(1) if shown else '?'}, GNU Go says {engine}: dispute")
            send("DisputeDeadStones", [game["id"]])


def main() -> None:
    if not BOT_ADDR or not PASSWORD:
        sys.exit("BOT_ADDRESS and BOT_KEY_PASSWORD are required")
    log(f"house bot {BOT_ADDR} on {REALM}")
    while True:
        try:
            count = int(re.search(r"\((\d+) uint64\)", qeval("GameCount()")).group(1))
            for gid in range(max(1, count - SCAN_BACK + 1), count + 1):
                game = get_game(gid)
                if game["status"] in ("Open", "Active", "Scoring"):
                    handle(game)
        except Exception as exc:  # noqa: BLE001 - the bot must keep running; every error is reported
            report(f"tick failed: {type(exc).__name__}: {exc}", exc)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
