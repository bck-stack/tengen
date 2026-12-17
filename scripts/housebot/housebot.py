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
import urllib.error
import urllib.request

RPC = os.environ.get("TENGEN_RPC", "https://rpc.onyx.testnets.gno.land:443")
# Other operators' Onyx RPCs, comma-separated. On 8-11 Dec the official RPC stopped answering
# for 4-25 min several times a day while blocks went on (gnolang/gno#6604); the bot sat idle.
RPCS = [RPC] + [u.strip() for u in os.environ.get("TENGEN_RPC_FALLBACKS", "").split(",") if u.strip() and u.strip() != RPC]
_rpc_index = 0


def rpc() -> str:
    return RPCS[_rpc_index]


def switch_rpc(reason: str) -> None:
    """After an RPC-level failure, the next try goes to the next RPC in the list (round robin).

    A transaction is signed here; the RPC only relays it, so any Onyx RPC will do. The account
    sequence number keeps a move from landing twice. With one RPC configured this does nothing.
    """
    global _rpc_index
    if len(RPCS) < 2:
        return
    old = rpc()
    _rpc_index = (_rpc_index + 1) % len(RPCS)
    log(f"RPC {old} failed ({reason[:120]}); next try on {rpc()}")


class RpcError(RuntimeError):
    """The RPC answered with a JSON-RPC error (no "result"), not with the realm's answer."""


# Errors that say the RPC, not the realm, failed: a timeout, a refused or dropped connection,
# a load balancer page (502/503) where JSON was expected, or a JSON-RPC error envelope.
RPC_ERRORS = (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError, RpcError)
CHAIN = os.environ.get("TENGEN_CHAIN", "onyx-1")
REALM = os.environ.get("TENGEN_REALM", "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3")
GNOKEY = os.environ.get("GNOKEY_BIN", "gnokey")
KEY = os.environ.get("BOT_KEY_NAME", "tengen_bot")
BOT_ADDR = os.environ.get("BOT_ADDRESS", "")
PASSWORD = os.environ.get("BOT_KEY_PASSWORD", "")
GNUGO = os.environ.get("GNUGO_BIN", "gnugo")
LEVEL = os.environ.get("GNUGO_LEVEL", "8")
POLL_SECONDS = float(os.environ.get("POLL_SECONDS", "10"))
SCAN_BACK = int(os.environ.get("SCAN_BACK", "60"))
COLS = "ABCDEFGHJKLMNOPQRST"
# Mainnet: the bot pays real GNOT, so it plays within a budget. Both are 0 (off) on the testnet.
# Below RESERVE_UGNOT the bot does not go silent in a game: its next move carries FAREWELL as its
# on-chain note and it resigns. The reserve pays for a few such goodbyes; below
# ACCEPT_MIN_UGNOT it leaves new challenges open.
RESERVE_UGNOT = int(os.environ.get("RESERVE_UGNOT", "0"))
ACCEPT_MIN_UGNOT = int(os.environ.get("ACCEPT_MIN_UGNOT", "0"))
FAREWELL = os.environ.get(
    "FAREWELL", "The house bot has used up its GNOT, so it resigns here. The dojo's engine lives on chain and still plays: r/tengen/v3/dojo/v4"
)
GAS_WANTED = 120_000_000  # the fee on the testnet: 1 ugnot per 1000 gas

try:  # optional
    import sentry_sdk

    if os.environ.get("SENTRY_DSN"):
        sentry_sdk.init(dsn=os.environ["SENTRY_DSN"], environment=os.environ.get("SENTRY_ENVIRONMENT", "onyx"))
    else:
        sentry_sdk = None  # type: ignore[assignment]
except ImportError:  # pragma: no cover
    sentry_sdk = None  # type: ignore[assignment]


def log(msg: str) -> None:
    print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), msg, flush=True)


def report(
    problem: str,
    exc: BaseException | None = None,
    level: str = "error",
    prefix: str = "PROBLEM",
    rpc_url: str | None = None,
    fingerprint: list[str] | None = None,
) -> None:
    log(f"{prefix} {problem}")
    if sentry_sdk is None:
        return
    with sentry_sdk.new_scope() as scope:
        scope.set_tag("component", "housebot")
        # A timeout does not name its host; this is the RPC the failed call went to (report runs
        # before switch_rpc moves on).
        scope.set_tag("rpc", rpc_url or rpc())
        if fingerprint:
            scope.fingerprint = fingerprint
        if exc is not None:
            sentry_sdk.capture_exception(exc)
        else:
            sentry_sdk.capture_message(problem, level=level)


def failure_reason(text: str) -> tuple[str, bool]:
    """The line that explains a failed gnokey call, and whether a later try can succeed.

    gnokey prints its "Enter password." prompt before anything else, so the raw output
    used to put the prompt, not the cause, in the Sentry title. RPC timeouts and
    unreachable nodes are transient: the next tick sends the move again.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and ln.strip() != "Enter password."]
    realm = next((ln for ln in lines if ln.startswith("tengen:") or "tengen: " in ln), None)
    if realm:
        return realm[realm.index("tengen:"):], False
    data = next((ln[len("Data:"):].strip() for ln in lines if ln.startswith("Data:")), None)
    reason = data or (lines[0] if lines else "no output")
    transient = any(k in reason.lower() for k in ("timeout", "timed out", "connection refused", "connection reset", "eof", "502", "503"))
    return reason, transient


READ_TIMEOUT = float(os.environ.get("RPC_READ_TIMEOUT", "15"))
# 13 Dec 2026: two fallback RPCs answered every read from the VM with HTTP 403, and curl's same
# request with 200. They refuse urllib's default "Python-urllib/3.x"; Hazen accepts a client that
# names itself, ITRocket does not (it is off the list). gnokey's own Go client is accepted by both.
USER_AGENT = "tengen-housebot/1.0 (+https://github.com/bck-stack)"


def abci(path: str, data: str) -> str:
    """A read query, tried on every RPC in the list before it fails.

    11 Dec 20:27 to 12 Dec 11:17 UTC the bot had two RPCs and 15 failed reads: 7 were AviaOne
    answering -32600 "i/o timeout" once, 8 were the official RPC timing out. Each failed read failed
    its tick, and the next tick went to the other RPC; four times that was the official RPC during
    one of its outages or within 20 minutes of one, so a second tick failed too. endpoints-api.cumulo.com.es,
    probing from four regions, scores the official RPC 52 of 100 and lists four other operators'
    Onyx RPCs at 89 to 100. A read now moves to the next RPC at once; only a read that fails on
    every RPC fails the tick, which is an outage and is reported as one. Each move is still
    reported, as a warning grouped by the RPC that failed.
    """
    failures: list[tuple[str, BaseException]] = []
    for attempt in range(len(RPCS)):
        tried = rpc()
        try:
            answer = _abci_once(path, data)
        except RPC_ERRORS as exc:
            failures.append((tried, exc))
            if attempt + 1 == len(RPCS):
                break
            switch_rpc(f"{type(exc).__name__}: {exc}")
            continue
        for url, exc in failures:
            report(
                f"RPC {failed_host(url)} failed on a read ({type(exc).__name__}: {str(exc)[:160]}); {failed_host(rpc())} answered",
                level="warning",
                prefix="WARN",
                rpc_url=url,
                fingerprint=["rpc-failover", failed_host(url)],
            )
        return answer
    raise failures[-1][1]


def failed_host(url: str) -> str:
    return url.split("//", 1)[-1].split("/", 1)[0]


def _abci_once(path: str, data: str) -> str:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "abci_query",
                       "params": {"path": path, "data": __import__("base64").b64encode(data.encode()).decode()}})
    req = urllib.request.Request(rpc(), data=body.encode(), headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=READ_TIMEOUT) as r:
        raw = r.read()
    envelope = json.loads(raw)
    # 11 Dec 08:45 UTC: an answer without "result" raised a bare KeyError('result') and the body
    # was lost. By JSON-RPC a response carries either "result" or "error"; realm errors come
    # inside result.response, so a missing "result" is the RPC's failure.
    if not isinstance(envelope, dict) or "result" not in envelope:
        body = json.dumps(envelope.get("error")) if isinstance(envelope, dict) and "error" in envelope else raw[:200].decode("utf-8", "replace")
        raise RpcError(f"{rpc()} answered without a result: {body[:200]}")
    res = envelope["result"]["response"]["ResponseBase"]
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


def call_cmd(func: str, args: list, gas: int, simulate_only: bool = False) -> list[str]:
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", REALM, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    if simulate_only:
        cmd += ["-simulate", "only"]
    return cmd + ["-gas-fee", f"{-(-gas // 1000)}ugnot", "-gas-wanted", str(gas), "-insecure-password-stdin",
                  "-broadcast", "-chainid", CHAIN, "-remote", rpc(), KEY]


def estimated_gas(func: str, args: list) -> int:
    """The gas a call needs plus 30%, from a simulation; GAS_WANTED when the simulation says nothing.

    A 9x9 move used 22M gas on average and 64M at most over three testnet games, and the whole
    fee is charged whatever the call uses: a flat 120M costs about five times what a move needs.
    """
    out = subprocess.run(call_cmd(func, args, GAS_WANTED, simulate_only=True), input=(PASSWORD + "\n").encode(),
                         capture_output=True, timeout=180)
    used = re.search(rb"GAS USED:\s+(\d+)", out.stdout + out.stderr)
    return min(GAS_WANTED, int(int(used.group(1)) * 1.3)) if used else GAS_WANTED


def send(func: str, args: list, landed=None) -> bool:
    cmd = call_cmd(func, args, estimated_gas(func, args) if RESERVE_UGNOT else GAS_WANTED)
    out = subprocess.run(cmd, input=(PASSWORD + "\n").encode(), capture_output=True, timeout=180)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(PASSWORD, "***") if PASSWORD else ""
    if "OK!" in text:
        height = re.search(r"HEIGHT:\s+(\d+)", text)
        log(f"sent {func} {args} at {height.group(1) if height else '?'}")
        return True
    reason, transient = failure_reason(text)
    # A lagging RPC node can still see the previous turn; the next tick tries again.
    if "not your turn" in reason or "not active" in reason:
        log(f"skip {func} {args}: {reason}")
        return False
    if transient:
        # "request timeout" from the RPC can come after the transaction was committed (9 Dec,
        # game 22: J8 landed at move 45 although the call timed out). Read the game back before
        # raising an alarm; only a move that is really missing is reported.
        if landed is not None and "timeout" in reason.lower():
            for _ in range(4):
                time.sleep(5)
                try:
                    if landed():
                        log(f"{func} {args}: the RPC timed out but the transaction was committed")
                        return True
                except Exception:  # noqa: BLE001 - reading the chain failed as well: report below
                    break
        report(f"{func} {args} not sent, retrying next tick: {reason}", level="warning")
        switch_rpc(reason)
        return False
    report(f"{func} {args} failed: {reason}")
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
            if ACCEPT_MIN_UGNOT and bot_balance_ugnot() < ACCEPT_MIN_UGNOT:
                log(f"game {game['id']} left open: not enough GNOT for another game")
                return
            send("AcceptChallenge", [game["id"]], landed=lambda: get_game(game["id"])["status"] != "Open")
        return
    color = my_color(game)
    if color is None:
        return
    out_of_budget = RESERVE_UGNOT > 0 and status == "Active" and bot_balance_ugnot() < RESERVE_UGNOT
    if out_of_budget and FAREWELL[:40] in qeval(f"GetMoveNotes({game['id']})"):
        # The goodbye is on the board already; only the resignation is missing.
        send("Resign", [game["id"]], landed=lambda: get_game(game["id"])["status"] != "Active")
        return
    if status == "Active" and game["turn"][:1] == color:
        move = gnugo(game, [f"genmove {color}"])[0].upper()
        moved = lambda: get_game(game["id"])["moves"] > game["moves"] or get_game(game["id"])["status"] != "Active"  # noqa: E731
        if move == "RESIGN":
            send("Resign", [game["id"]], landed=lambda: get_game(game["id"])["status"] != "Active")
        elif move == "PASS":
            send("Pass", [game["id"]], landed=moved)
        elif out_of_budget:
            if send("PlayMoveWithNote", [game["id"], move, FAREWELL], landed=moved):
                send("Resign", [game["id"]], landed=lambda: get_game(game["id"])["status"] != "Active")
        else:
            send("PlayMove", [game["id"], move], landed=moved)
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


# A move costs about 0.3 GNOT, mostly the storage deposit for the game record.
LOW_BALANCE_UGNOT = int(os.environ.get("LOW_BALANCE_UGNOT", "20000000"))
BALANCE_EVERY_SECONDS = 3600
_last_balance_check = 0.0
_low_reported_day = ""


def bot_balance_ugnot() -> int:
    raw = abci(f"bank/balances/{BOT_ADDR}", "")
    match = re.search(r"(\d+)ugnot", raw)
    return int(match.group(1)) if match else 0


def check_balance(now: float) -> None:
    """Once an hour; reports once a day while the bot is low, so it never goes quiet unnoticed."""
    global _last_balance_check, _low_reported_day
    if now - _last_balance_check < BALANCE_EVERY_SECONDS:
        return
    _last_balance_check = now
    balance = bot_balance_ugnot()
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    if balance < LOW_BALANCE_UGNOT and _low_reported_day != day:
        _low_reported_day = day
        report(f"house bot balance low: {balance / 1e6:.2f} GNOT left (about {balance // 300000} moves)", level="warning")


STREAK_REMINDER_SECONDS = 3600


class FailureStreak:
    """One error report per outage, not one per tick.

    On 8 Dec the Onyx RPC (rpc.onyx.testnets.gno.land) stopped answering for everyone and every
    40 s tick sent a new event to the error tracker, about 90 an hour into a quota shared with other
    projects. Now the first failed tick of a streak is reported, a still-failing streak is reported
    once an hour with its count, a different error is reported when it first appears, and the
    recovery is reported once. Every tick is still written to the local log.
    """

    def __init__(self) -> None:
        self.started: float | None = None
        self.count = 0
        self.kinds: set[str] = set()
        self.last_reminder = 0.0

    def failed(self, exc: BaseException, now: float) -> None:
        kind = type(exc).__name__
        line = f"tick failed: {kind}: {exc}"
        if self.started is None:
            self.started, self.count, self.kinds, self.last_reminder = now, 0, set(), now
        self.count += 1
        if kind not in self.kinds:
            self.kinds.add(kind)
            report(line, exc)
        elif now - self.last_reminder >= STREAK_REMINDER_SECONDS:
            self.last_reminder = now
            report(f"still failing for {int((now - self.started) // 60)} min ({self.count} ticks): {line}", level="warning")
        else:
            log("PROBLEM " + line)

    def succeeded(self, now: float) -> None:
        if self.started is None:
            return
        report(
            f"recovered after {self.count} failed ticks over {int((now - self.started) // 60)} min ({', '.join(sorted(self.kinds))})",
            level="info",
            prefix="OK",
        )
        self.started, self.count, self.kinds = None, 0, set()


def main() -> None:
    if not BOT_ADDR or not PASSWORD:
        sys.exit("BOT_ADDRESS and BOT_KEY_PASSWORD are required")
    log(f"house bot {BOT_ADDR} on {REALM} via {', '.join(RPCS)}")
    streak = FailureStreak()
    while True:
        try:
            check_balance(time.time())
            count = int(re.search(r"\((\d+) uint64\)", qeval("GameCount()")).group(1))
            for gid in range(max(1, count - SCAN_BACK + 1), count + 1):
                game = get_game(gid)
                if game["status"] in ("Open", "Active", "Scoring"):
                    handle(game)
            streak.succeeded(time.time())
        except Exception as exc:  # noqa: BLE001 - the bot must keep running; every error is reported
            streak.failed(exc, time.time())
            if isinstance(exc, RPC_ERRORS):
                switch_rpc(f"{type(exc).__name__}: {exc}")
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
