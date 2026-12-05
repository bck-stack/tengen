"""Replay the Onyx testnet demo games on Tengen v3 with real transactions.

Each step is one `gnokey maketx call` from one of three local test keys. The key password
is read from tengen/.env (GNO_KEY_PASSWORD) and passed on stdin; it is never printed.
Every transaction is logged to docs/testnet-v3-games-log.json (step, call, hash, height, result).

Usage: python scripts/replay_v3.py [--only N]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = str(Path.home() / ".gno" / "bin" / "gnokey.exe")
REMOTE = "https://rpc.onyx.testnets.gno.land:443"
CHAIN = "onyx-1"
OWNER = "g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl"
TENGEN = f"gno.land/r/{OWNER}/tengen/v3"
CUP = f"gno.land/r/{OWNER}/tengen/v3/cup"
KEYS = {
    "deployer": ("tengen_deployer", "g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl"),
    "p2": ("tengen_p2", "g138lcdzqvfz8t3tnp8qh953qqtv5p3v7n5aemql"),
    "p3": ("tengen_p3", "g1st3jmvqadpnfw9k5q7gf7ggju758f0gulgj9h9"),
}
LOG_PATH = ROOT / "docs" / "testnet-v3-games-log.json"
COLS = "ABCDEFGHJKLMNOPQRST"


def password(name: str) -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    raise SystemExit(f"{name} missing in tengen/.env")


# Player 3's key has its own password; the deployer and player 2 share one.
PASSWORDS = {"deployer": password("GNO_KEY_PASSWORD"), "p2": password("GNO_KEY_PASSWORD"),
             "p3": password("GNO_PLAYER3_PASSWORD")}
LOG: list[dict] = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []


def save() -> None:
    LOG_PATH.write_text(json.dumps(LOG, indent=2) + "\n", encoding="utf-8")


def call(who: str, func: str, args: list, *, pkg: str = TENGEN, game: str, expect_fail: bool = False,
         gas: int = 120_000_000) -> dict:
    key, _ = KEYS[who]
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", pkg, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    if expect_fail:
        # Skip the local simulation so the refused call lands on chain as a failed transaction.
        cmd += ["-simulate", "skip"]
    cmd += ["-gas-fee", f"{gas // 1000}ugnot", "-gas-wanted", str(gas), "-insecure-password-stdin",
            "-broadcast", "-chainid", CHAIN, "-remote", REMOTE, key]
    for attempt in range(5):
        # Bytes, not text: on Windows text mode would send "\r\n" and gnokey would read the "\r".
        pw = PASSWORDS[who]
        out = subprocess.run(cmd, input=(pw + "\n").encode(), capture_output=True, timeout=180)
        text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(pw, "***")
        ok = "OK!" in text
        tx = re.search(r"TX HASH:\s+(\S+)", text)
        height = re.search(r"HEIGHT:\s+(\d+)", text)
        gas_used = re.search(r"GAS USED:\s+(\d+)", text)
        err = None if ok else (re.search(r"(tengen: [^\n\"]+|cup: [^\n\"]+)", text) or re.search(r"Msg Traces:\s*\n\s*0\s+\S+ - ([^\n]+)", text))
        if ok or expect_fail:
            break
        # The RPC sits behind a load balancer and a node can lag a block or two: a refused
        # simulation ("not your turn") is retried after the previous transaction has spread.
        time.sleep(5)
    entry = {
        "game": game, "who": who, "func": func, "args": [str(a) for a in args], "ok": ok,
        "expected_failure": expect_fail, "tx_hash": tx.group(1) if tx else None,
        "height": int(height.group(1)) if height else None, "gas_used": int(gas_used.group(1)) if gas_used else None,
        "error": err.group(1).strip() if err else None,
    }
    LOG.append(entry)
    save()
    mark = "OK " if ok else ("REFUSED (expected)" if expect_fail else "FAIL")
    print(f"[{game}] {who} {func} {' '.join(map(str, args))} -> {mark} {entry['height']} {entry['error'] or ''}", flush=True)
    if not ok and not expect_fail:
        raise SystemExit(f"step failed: {func} {args}: {text[-600:]}")
    if ok and expect_fail:
        raise SystemExit(f"step should have been refused but succeeded: {func} {args}")
    return entry


def qeval(expr: str) -> str:
    out = subprocess.run([GNOKEY, "query", "vm/qeval", "--data", expr, "-remote", REMOTE],
                         capture_output=True, text=True, timeout=60)
    return out.stdout


def qrender(path: str) -> str:
    out = subprocess.run([GNOKEY, "query", "vm/qrender", "--data", path, "-remote", REMOTE],
                         capture_output=True, text=True, timeout=60)
    return out.stdout


def game_count() -> int:
    for _ in range(10):
        m = re.search(r"\((\d+) uint64\)", qeval(f"{TENGEN}.GameCount()"))
        if m:
            return int(m.group(1))
        time.sleep(2)
    raise SystemExit("GameCount unreadable")


def dead_revision(gid: int) -> int:
    # GameView field 21 is DeadRevision (0-based): read it positionally from the qeval struct.
    for _ in range(10):
        raw = qeval(f"{TENGEN}.GetGame({gid})")
        vals = re.findall(r"\((\d+) uint64\)", raw)
        # uint64 fields in order: ID, DeadRevision
        if len(vals) >= 2:
            return int(vals[1])
        time.sleep(2)
    raise SystemExit("DeadRevision unreadable")


def chain_height() -> int:
    with urllib.request.urlopen(REMOTE + "/status", timeout=30) as r:
        return int(json.load(r)["result"]["sync_info"]["latest_block_height"])


def sgf_moves(sgf: str, size: int) -> list[str]:
    out = []
    for color, pt in re.findall(r";([BW])\[([a-s]{0,2})\]", sgf):
        if not pt:
            out.append("PASS")
        else:
            x, y = ord(pt[0]) - 97, ord(pt[1]) - 97
            out.append(f"{COLS[x]}{size - y}")
    return out


def v1_sgf(n: int) -> str:
    raw = qeval(f"gno.land/r/{OWNER}/tengen.GetGameSGF({n})")
    m = re.search(r'\("(.*)" string\)', raw)
    if not m:
        raise SystemExit(f"v1 SGF {n} unreadable")
    return m.group(1)


def new_game(who: str, func: str, args: list, game: str) -> int:
    before = game_count()
    call(who, func, args, game=game)
    for _ in range(15):
        if game_count() > before:
            return before + 1
        time.sleep(2)
    raise SystemExit("new game id not visible")


def play(gid: int, moves: list[str], black: str, white: str, game: str) -> None:
    for i, mv in enumerate(moves):
        who = black if i % 2 == 0 else white
        if mv == "PASS":
            call(who, "Pass", [gid], game=game)
        else:
            call(who, "PlayMove", [gid, mv], game=game)


def main() -> None:
    only = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None
    p2 = KEYS["p2"][1]
    p3 = KEYS["p3"][1]
    dep = KEYS["deployer"][1]

    start = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else None

    def want(n: int) -> bool:
        if start is not None:
            return n >= start
        return only is None or only == n

    if want(1):
        g = "#1 full game + revision race"
        gid = new_game("deployer", "CreateChallenge", [9, 75, "black", p2, 200], g)
        call("p2", "AcceptChallenge", [gid], game=g)
        play(gid, sgf_moves(v1_sgf(1), 9), "deployer", "p2", g)
        seen_by_white = dead_revision(gid)
        call("deployer", "MarkDeadGroup", [gid, "B5"], game=g)
        # White's confirm built on the selection before Black's toggle: v2 and later refuse it.
        call("p2", "ConfirmDeadStones", [gid, seen_by_white], game=g, expect_fail=True)
        rev = dead_revision(gid)
        call("p2", "ConfirmDeadStones", [gid, rev], game=g)
        call("deployer", "ConfirmDeadStones", [gid, rev], game=g)

    if want(2):
        g = "#2 capture and resign"
        gid = new_game("deployer", "CreateChallenge", [9, 75, "black", p2, 200], g)
        call("p2", "AcceptChallenge", [gid], game=g)
        play(gid, sgf_moves(v1_sgf(2), 9), "deployer", "p2", g)
        call("p2", "Resign", [gid], game=g)

    if want(3):
        g = "#3 timeout before White moved (unrated)"
        gid = new_game("deployer", "CreateChallenge", [9, 75, "black", p2, 3], g)
        call("p2", "AcceptChallenge", [gid], game=g)
        last = call("deployer", "PlayMove", [gid, "E5"], game=g)["height"]
        while chain_height() <= last + 4:
            time.sleep(3)
        call("deployer", "ClaimTimeout", [gid], game=g)

    if want(4):
        g = "#4 dead-stone dispute"
        gid = new_game("p2", "CreateChallenge", [9, 75, "black", dep, 200], g)
        call("deployer", "AcceptChallenge", [gid], game=g)
        play(gid, ["E5", "C3", "PASS", "PASS"], "p2", "deployer", g)
        call("deployer", "MarkDeadGroup", [gid, "E5"], game=g)
        call("p2", "DisputeDeadStones", [gid], game=g)
        play(gid, ["G7", "G3", "PASS", "PASS"], "p2", "deployer", g)
        rev = dead_revision(gid)
        call("p2", "ConfirmDeadStones", [gid, rev], game=g)
        call("deployer", "ConfirmDeadStones", [gid, rev], game=g)

    if want(5):
        g = "#5 19x19 correspondence"
        moves = sgf_moves(v1_sgf(5), 19)
        if "--resume5" in sys.argv:
            # Continue game 5 from the moves already on chain (a key ran out of test GNOT).
            gid = 5
            done = len(sgf_moves(re.search(r'\("(.*)" string\)', qeval(f"{TENGEN}.GetGameSGF(5)")).group(1), 19))
            for i in range(done, len(moves)):
                who = "deployer" if i % 2 == 0 else "p2"
                call(who, "Pass" if moves[i] == "PASS" else "PlayMove", [gid] if moves[i] == "PASS" else [gid, moves[i]], game=g)
        else:
            gid = new_game("deployer", "CreateCorrespondenceChallenge", [19, 65, "black", p2, 3], g)
            call("p2", "AcceptChallenge", [gid], game=g)
            play(gid, moves, "deployer", "p2", g)
        call("p2", "Resign", [gid], game=g)

    if want(6):
        g = "cup"
        if "--resume-cup" not in sys.argv:
            call("deployer", "CreateCup", ["Onyx Opening Cup", "round-robin", 9, 75, 3, 1], pkg=CUP, game=g)
        cup_id = int(re.search(r"\((\d+) uint64\)", qeval(f"{CUP}.CupCount()")).group(1))
        if "--resume-cup" not in sys.argv:
            call("p2", "JoinCup", [cup_id], pkg=CUP, game=g)
        call("p3", "JoinCup", [cup_id], pkg=CUP, game=g)
        call("deployer", "StartCup", [cup_id], pkg=CUP, game=g)
        page = qrender(f"{CUP}:cup/{cup_id}")
        by_addr = {v[1]: k for k, v in KEYS.items()}
        v1_moves = {
            frozenset((p2, p3)): (sgf_moves(v1_sgf(6), 9), "white_resigns"),
            frozenset((p2, dep)): (sgf_moves(v1_sgf(7), 9), "black_resigns"),
            frozenset((dep, p3)): (sgf_moves(v1_sgf(8), 9), "score"),
        }
        for rnd, block in enumerate(re.split(r"### Round \d+", page)[1:], start=1):
            for board, black, white in re.findall(
                r"^\| (\d+) \| \[[^\]]+\]\(/r/[^)]*:player/(g1\w+)\) \| \[[^\]]+\]\(/r/[^)]*:player/(g1\w+)\)",
                block, flags=re.M):
                b, w = by_addr[black], by_addr[white]
                moves, ending = v1_moves[frozenset((black, white))]
                cg = f"cup round {rnd}"
                gid = new_game(b, "CreateCorrespondenceChallenge", [9, 75, "black", white, 1], cg)
                call(w, "AcceptChallenge", [gid], game=cg)
                call(b, "LinkMatch", [cup_id, rnd, int(board) - 1, gid], pkg=CUP, game=cg)
                play(gid, moves, b, w, cg)
                if ending == "white_resigns":
                    call(w, "Resign", [gid], game=cg)
                elif ending == "black_resigns":
                    call(b, "Resign", [gid], game=cg)
                else:
                    rev = dead_revision(gid)
                    call(b, "ConfirmDeadStones", [gid, rev], game=cg)
                    call(w, "ConfirmDeadStones", [gid, rev], game=cg)
                call("deployer", "RecordMatchResult", [cup_id, rnd, int(board) - 1], pkg=CUP, game=cg)

    if "--resume4" in sys.argv:
        g = "#4 dead-stone dispute"
        gid = 4
        # Black's pass already landed (its broadcast reply came from a lagging node).
        call("deployer", "Pass", [gid], game=g)
        call("deployer", "MarkDeadGroup", [gid, "E5"], game=g)
        call("p2", "DisputeDeadStones", [gid], game=g)
        play(gid, ["G7", "G3", "PASS", "PASS"], "p2", "deployer", g)
        rev = dead_revision(gid)
        call("p2", "ConfirmDeadStones", [gid, rev], game=g)
        call("deployer", "ConfirmDeadStones", [gid, rev], game=g)

    if want(9):
        g = "#9 open challenge"
        new_game("deployer", "CreateCorrespondenceChallenge", [9, 75, "auto", "", 3], g)


if __name__ == "__main__":
    main()
