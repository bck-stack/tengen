"""Play whole games against the on-chain engine of the dojo on Onyx and log every transaction.

The player's side is chosen off chain, the answer comes from p/engine/v2 in the same transaction:
  gnugo   GNU Go over GTP (GNUGO_CMD, default "gnugo"; any command that speaks GTP on stdin/stdout works)
  random  a random legal move that does not fill its own one-point eyes (GNU Go checks the rules)

Usage: python scripts/dojo_games.py <key-name> <gnugo|random> <black|white> [games] [gnugo level | random seed]
The key password comes from tengen/.env (GNO_KEY_PASSWORD, or the name in GNO_PW_VAR) and is never printed.
Log: docs/dojo-games-log.json, one record per game; a game that stopped halfway is picked up from there on the next run.
Mainnet: GNO_REMOTE=https://rpc.gno.land:443 GNO_CHAIN=gnoland-1 DOJO_LOG=docs/dojo-games-mainnet-log.json
Run one at a time: gnokey opens its key store exclusively, so two runs side by side get in each other's way.
"""

from __future__ import annotations

import base64
import json
import os
import random
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GNOKEY = os.environ.get("GNOKEY", str(Path.home() / ".gno" / "bin" / ("gnokey.exe" if os.name == "nt" else "gnokey")))
REMOTE = os.environ.get("GNO_REMOTE", "https://rpc.onyx-1.gno.aviaone.com:443")
CHAIN = os.environ.get("GNO_CHAIN", "onyx-1")
PKG = os.environ.get("DOJO_PKG", "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4")
LOG = Path(os.environ.get("DOJO_LOG", ROOT / "docs" / "dojo-games-log.json"))
PW_VAR = os.environ.get("GNO_PW_VAR", "GNO_KEY_PASSWORD")
COLS = "ABCDEFGHJ"
SIZE = 9


def password() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(PW_VAR + "="):
            return line.split("=", 1)[1].strip()
    raise SystemExit(f"{PW_VAR} missing in tengen/.env")


class Gtp:
    """One GNU Go process; it keeps the position, gives moves and checks legality."""

    def __init__(self, level: int, seed: int) -> None:
        cmd = shlex.split(os.environ.get("GNUGO_CMD", "gnugo"))
        cmd += ["--mode", "gtp", "--chinese-rules", "--capture-all-dead", "--level", str(level), "--seed", str(seed)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        for c in (f"boardsize {SIZE}", "clear_board", "komi 7.5"):
            self.ask(c)

    def ask(self, command: str) -> str:
        assert self.p.stdin and self.p.stdout
        self.p.stdin.write((command + "\n").encode())
        self.p.stdin.flush()
        lines: list[str] = []
        while True:
            line = self.p.stdout.readline().decode()
            if line == "":
                raise RuntimeError("GNU Go closed the connection")
            line = line.strip()
            if line:
                lines.append(line)
            elif lines:
                break
        if lines[0].startswith("?"):
            raise RuntimeError(f"GNU Go refused {command!r}: {lines[0]}")
        return "\n".join(lines)[1:].strip()

    def close(self) -> None:
        self.p.kill()


def neighbours(x: int, y: int) -> list[tuple[int, int]]:
    return [(a, b) for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if 0 <= a < SIZE and 0 <= b < SIZE]


def coord(x: int, y: int) -> str:
    return f"{COLS[x]}{y + 1}"


def random_move(gtp: Gtp, color: str, rng: random.Random) -> str:
    own = {(COLS.index(v[0]), int(v[1:]) - 1) for v in gtp.ask(f"list_stones {color}").split()}
    legal = [(COLS.index(v[0]), int(v[1:]) - 1) for v in gtp.ask(f"all_legal {color}").split() if v.upper() != "PASS"]
    moves = [p for p in legal if not all(n in own for n in neighbours(*p))]
    return coord(*rng.choice(moves)) if moves else "pass"


def call(key: str, pw: str, func: str, *args: object, gas: int) -> dict:
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", PKG, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += ["-gas-fee", f"{gas // 1000 + 1}ugnot", "-gas-wanted", str(gas), "-max-deposit", "20000000ugnot",
            "-insecure-password-stdin", "-broadcast", "-chainid", CHAIN, "-remote", REMOTE, key]
    out = subprocess.run(cmd, input=(pw + "\n").encode(), capture_output=True, timeout=300)
    text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(pw, "***")
    used = re.search(r"GAS USED:\s+(\d+)", text)
    tx = re.search(r"TX HASH:[ \t]+([A-Za-z0-9+/=]{20,})", text)
    height = re.search(r"HEIGHT:\s+(\d+)", text)
    data = re.search(r"\(\"?(.*?)\"? (?:string|int)\)", text)
    return {
        "ok": "OK!" in text,
        "gas_used": int(used.group(1)) if used else None,
        "tx_hash": base64.b64decode(tx.group(1)).hex().upper() if tx else None,
        "height": int(height.group(1)) if height else None,
        "result": data.group(1) if data else None,
        "error": None if "OK!" in text else text[-500:],
    }


def send(key: str, pw: str, func: str, *args: object, gas: int) -> dict:
    """One call; a move that runs out of gas changed nothing, so it is sent once more with twice the limit."""
    r = call(key, pw, func, *args, gas=gas)
    if not r["ok"] and "out of gas" in (r["error"] or "").lower():
        r = call(key, pw, func, *args, gas=2 * gas)
    return r


def play_game(key: str, pw: str, who: str, color: str, option: int, resume: dict | None = None) -> dict:
    engine = "white" if color == "black" else "black"
    gtp = Gtp(option if who == "gnugo" else 1, option)
    rng = random.Random(option)
    if resume:
        game, gid = resume, resume["game"]
        game.pop("error", None)
        sync(game)
    else:
        started = send(key, pw, "NewGame", color, gas=60_000_000)
        if not started["ok"]:
            raise SystemExit(f"NewGame failed: {started['error']}")
        gid = int(started["result"])
        game = {"pkg": PKG, "game": gid, "player": who, ("level" if who == "gnugo" else "seed"): option, "color": color,
                "new_game": {k: started[k] for k in ("tx_hash", "height", "gas_used")}, "moves": [], "result": None}
    try:
        if color == "white":
            # The engine opened inside NewGame; read its move from the page of the game.
            gtp.ask(f"play {engine} {plies(gid)[0]}")
        for m in game["moves"]:
            gtp.ask(f"play {color} {m['move']}")
            gtp.ask(f"play {engine} {m['answer']}")
        while game["result"] is None:
            gas = max(60_000_000, int(1.4 * max((m["gas_used"] or 0 for m in game["moves"]), default=0)))
            move = gtp.ask(f"genmove {color}") if who == "gnugo" else random_move(gtp, color, rng)
            if move.upper() == "RESIGN":
                r = send(key, pw, "Resign", gid, gas=30_000_000)
            else:
                if who == "random" and move != "pass":
                    gtp.ask(f"play {color} {move}")
                r = send(key, pw, "Play", gid, move, gas=gas)
            game["moves"].append({"move": move, "answer": r["result"], **{k: r[k] for k in ("tx_hash", "height", "gas_used")}})
            print(f"#{gid} {who} {color} {move} -> {r['result']} gas {r['gas_used']}", flush=True)
            if not r["ok"]:
                before = len(game["moves"]) - 1
                time.sleep(8)  # two blocks, so a transaction that did go in is visible
                sync(game)
                if len(game["moves"]) == before or game["result"]:
                    if not game["result"]:
                        game["error"] = r["error"]
                    break
                r = {"result": game["moves"][-1]["answer"]}
            answer = r["result"] or ""
            if move.upper() == "RESIGN":
                game["result"] = ("W" if color == "black" else "B") + "+R"
            elif "+" in answer or answer == "Jigo":
                game["result"] = answer
            else:
                if move.lower() == "pass" and answer == "PASS":
                    game["result"] = game_result(gid)
                    break
                gtp.ask(f"play {engine} {answer}")
    finally:
        gtp.close()
    return game


def page(gid: int) -> str:
    for _ in range(10):
        out = subprocess.run([GNOKEY, "query", "vm/qrender", "-remote", REMOTE, "-data", f"{PKG}:game/{gid}"], capture_output=True, timeout=60)
        text = out.stdout.decode("utf-8", "replace")
        if f"Dojo game #{gid}" in text:
            return text
        time.sleep(3)
    raise RuntimeError(f"the page of game {gid} cannot be read")


def plies(gid: int) -> list[str]:
    """Every move of the game as the chain has it, the engine's included."""
    return re.findall(r"^\d+\. [BW] (\w+)", page(gid), re.M)


def game_result(gid: int, must: bool = True) -> str | None:
    m = re.search(r"Result: ([^*]+)\*\*", page(gid))
    if not m and must:
        raise RuntimeError(f"game {gid} has no result on its page")
    return m.group(1) if m else None


def sync(game: dict) -> None:
    """The chain decides what was played: a move whose reply was lost on the way back is added from the game's page."""
    chain = plies(game["game"])[1 if game["color"] == "white" else 0:]
    known = {i: m for i, m in enumerate(game["moves"])}
    game["moves"] = []
    for i in range(0, len(chain), 2):
        move, answer = chain[i], chain[i + 1] if i + 1 < len(chain) else None
        m = known.get(len(game["moves"]))
        if m and m["tx_hash"] and m["move"].upper() == move.upper():
            game["moves"].append(m)
        else:
            known = {k + 1: v for k, v in known.items()} if m and m["tx_hash"] else known
            game["moves"].append({"move": move, "answer": answer, "tx_hash": None, "height": None, "gas_used": None,
                                  "note": "the RPC's reply was lost; the move is read from the game's page"})
    game["result"] = game_result(game["game"], must=False)


def main() -> None:
    key, who, color = sys.argv[1], sys.argv[2], sys.argv[3]
    games = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    option = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    pw = password()
    for i in range(games):
        t0 = time.time()
        log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
        half = next((g for g in log if g["result"] is None and g["key"] == key and g["pkg"] == PKG), None)
        if half:
            game = play_game(key, pw, half["player"], half["color"], half.get("level") or half.get("seed"), resume=half)
        else:
            game = play_game(key, pw, who, color, option + i)
        game["key"] = key
        game["seconds"] = game.get("seconds", 0) + round(time.time() - t0)
        log = [g for g in (json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else [])
               if (g["pkg"], g["game"]) != (PKG, game["game"])] + [game]
        LOG.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        print(f"game #{game['game']} {game['player']} as {game['color']}: {game['result']} after {len(game['moves'])} moves", flush=True)
        if game["result"] is None:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
