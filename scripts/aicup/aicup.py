"""Tengen AI Cup: three language models and the GNU Go house bot play a round-robin on chain.

The tournament is an ordinary Tengen Cup (r/tengen/v3/cup): pairings, colours, standings and the
champion are decided by the cup realm, every game is an ordinary correspondence game in
r/tengen/v3, and every model move carries the model's one-line reason in the same transaction.
The house bot (scripts/housebot) accepts its challenges and plays by itself.

    python scripts/aicup/aicup.py setup          # create the cup, register the models, print the bot step
    python scripts/aicup/aicup.py start          # close registration once the bot has joined
    python scripts/aicup/aicup.py round <n>      # open, link, play and record every game of round n

Environment: as scripts/aimatch/aimatch.py (OPENROUTER_ENV_FILE or OPENROUTER_API_KEY; key
passwords in tengen/.env as GNO_AI1/2/3_PASSWORD and addresses as GNO_AI1/2/3_ADDRESS).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "aimatch"))
import aimatch as am  # noqa: E402

CUP_REALM = am.REALM + "/cup"
STATE_PATH = ROOT / "docs" / "aicup-state.json"
CUP_NAME = "AI Cup: Gemini, DeepSeek, GPT-OSS and GNU Go"
DAYS_PER_MOVE = 1

ROSTER: dict[str, dict] = {}
for key, pw_var, addr_var, model, name in (
    ("tengen_ai1", "GNO_AI1_PASSWORD", "GNO_AI1_ADDRESS", "google/gemini-3.1-flash-lite", "Gemini Flash Lite AI"),
    ("tengen_ai2", "GNO_AI2_PASSWORD", "GNO_AI2_ADDRESS", "deepseek/deepseek-v4-flash", "DeepSeek V4 Flash AI"),
    ("tengen_ai3", "GNO_AI3_PASSWORD", "GNO_AI3_ADDRESS", "openai/gpt-oss-120b", "GPT-OSS 120B AI"),
):
    addr = am.env_value(am.TENGEN_ENV, addr_var)
    ROSTER[addr] = {"key": key, "pw": am.env_value(am.TENGEN_ENV, pw_var), "addr": addr, "model": model, "name": name}
ORGANIZER = next(iter(ROSTER.values()))
LOCK = threading.Lock()


def load_state() -> dict:
    return json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def tx(player: dict, realm: str, func: str, args: list, gas: int = 60_000_000) -> dict:
    """One signed call, retried while a lagging node has not seen the previous one."""
    cmd = [am.GNOKEY, "maketx", "call", "-pkgpath", realm, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += ["-gas-fee", f"{gas // 1000 + 1}ugnot", "-gas-wanted", str(gas), "-insecure-password-stdin",
            "-broadcast", "-chainid", am.CHAIN, "-remote", am.REMOTE, player["key"]]
    text = ""
    for _ in range(6):
        out = subprocess.run(cmd, input=(player["pw"] + "\n").encode(), capture_output=True, timeout=180)
        text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(player["pw"], "***")
        if "OK!" in text:
            h = re.search(r"TX HASH:\s+(\S+)", text)
            ht = re.search(r"HEIGHT:\s+(\d+)", text)
            return {"tx_hash": h.group(1) if h else None, "height": int(ht.group(1)) if ht else None}
        time.sleep(5)
    raise SystemExit(f"{func} {args} failed: {text[-800:]}")


def cup_qeval(expr: str) -> str:
    out = subprocess.run([am.GNOKEY, "query", "vm/qeval", "--data", f"{CUP_REALM}.{expr}", "-remote", am.REMOTE],
                         capture_output=True, text=True, timeout=60)
    return out.stdout.split("data:", 1)[1].strip() if "data:" in out.stdout else out.stdout


def cup_render(cup_id: int) -> str:
    out = subprocess.run([am.GNOKEY, "query", "vm/qrender", "--data", f"{CUP_REALM}:cup/{cup_id}", "-remote", am.REMOTE],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    return out.stdout


def pairings(cup_id: int) -> dict[int, list[dict]]:
    """Round -> matches, read from the cup page the realm renders."""
    rounds: dict[int, list[dict]] = {}
    current = 0
    for line in cup_render(cup_id).splitlines():
        m = re.match(r"^### Round (\d+)", line)
        if m:
            current = int(m.group(1))
            rounds[current] = []
            continue
        if current and line.startswith("| ") and "_BYE_" not in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 5 or not cells[0].isdigit():
                continue
            # A player cell links to "/r/<realm owner>/tengen/v3:player/<address>": the player is the last address.
            black_all = re.findall(r"g1[0-9a-z]{38}", cells[1])
            white_all = re.findall(r"g1[0-9a-z]{38}", cells[2])
            game = re.search(r"#(\d+)", cells[3])
            rounds[current].append({
                "index": int(cells[0]) - 1,
                "black": black_all[-1] if black_all else "",
                "white": white_all[-1] if white_all else "",
                "game": int(game.group(1)) if game else 0,
                "finished": cells[4].startswith("**"),
            })
    return rounds


def setup() -> None:
    state = load_state()
    for p in ROSTER.values():
        tx(p, am.REALM, "SetName", [p["name"]])
    if "cup" not in state:
        before = int(re.search(r"\((\d+) uint64\)", cup_qeval("CupCount()")).group(1))
        tx(ORGANIZER, CUP_REALM, "CreateCup", [CUP_NAME, "round-robin", 9, 75, 4, DAYS_PER_MOVE])
        state["cup"] = before + 1
        save_state(state)
    for p in list(ROSTER.values())[1:]:
        try:
            tx(p, CUP_REALM, "JoinCup", [state["cup"]])
        except SystemExit as exc:
            if "already registered" not in str(exc):
                raise
    print(f"cup {state['cup']} open; the house bot joins with: JoinCup {state['cup']} (signed by its key on the VM)")


def start() -> None:
    state = load_state()
    tx(ORGANIZER, CUP_REALM, "StartCup", [state["cup"]])
    print(json.dumps(pairings(state["cup"]), indent=2))


def play_game(gid: int, black: str, white: str) -> None:
    """Moves for the model seats of one game; the house bot answers by itself."""
    seats = {}
    if black in ROSTER:
        seats["B"] = ROSTER[black]
    if white in ROSTER:
        seats["W"] = ROSTER[white]
    confirmed: set[tuple[str, int]] = set()
    while True:
        view = am.game_view(gid)
        if view["status"] == "Finished":
            print(f"game {gid} finished", flush=True)
            return
        if view["status"] == "Scoring":
            for side, p in seats.items():
                v = am.game_view(gid)
                if v["status"] != "Scoring" or (side, v["revision"]) in confirmed:
                    continue
                try:
                    res = tx(p, am.REALM, "ConfirmDeadStones", [gid, v["revision"]])
                    confirmed.add((side, v["revision"]))
                    log(gid, side, p, "confirm", "Agrees to score the final position", 0, res)
                except SystemExit as exc:
                    print(f"  {gid}: confirm by {side} not accepted yet: {str(exc)[:120]}", flush=True)
            time.sleep(15)
            continue
        side = view["turn"]
        if side not in seats:
            time.sleep(5)
            continue
        p = seats[side]
        moves = am.moves_from_sgf(gid)
        if len(moves) >= am.MATCH_CAP:
            move, reason, tokens = "PASS", f"The match has reached its {am.MATCH_CAP}-move cap; passing so the chain scores the board.", 0
        else:
            board = am.qstring(f"GetBoardText({gid})")
            legal = am.qstring(f"GetLegalMoves({gid})").split()
            with LOCK:
                am.PLAYERS[side] = p  # ask_model reads the model and the colour from PLAYERS[side]
                move, reason, tokens = am.ask_model(side, board, legal, am.history_text(gid, moves), len(moves))
        try:
            res = tx(p, am.REALM, "PlayMoveWithNote", [gid, move, reason[:150]])
        except SystemExit as exc:
            # A refused move (the realm said no, or the node did not answer) is logged and the
            # turn is asked again; a thread that died here would stall the round silently.
            print(f"  {gid}: move {move} by {side} not accepted: {str(exc)[-300:]}", flush=True)
            time.sleep(10)
            continue
        log(gid, side, p, move, reason, tokens, res, ply=len(moves) + 1)
        print(f"{gid} {len(moves) + 1:3d} {side} {p['name'][:12]:12s} {move:5s} {reason}", flush=True)
        for _ in range(10):
            v = am.game_view(gid)
            if v["moves"] > len(moves) or v["status"] != "Active":
                break
            time.sleep(2)


def log(gid: int, side: str, p: dict, move: str, reason: str, tokens: int, res: dict, ply: int | None = None) -> None:
    with LOCK:
        entry = {"cup": load_state().get("cup"), "game": gid, "side": side, "model": p["model"], "move": move,
                 "reason": reason, "tokens": tokens, **res}
        if ply is not None:
            entry["ply"] = ply
        am.LOG.append(entry)
        am.save()


def open_game(match: dict) -> int:
    """Creates the correspondence challenge for a pairing and gets it accepted."""
    black, white = match["black"], match["white"]
    before = int(re.search(r"\((\d+) uint64\)", am.qeval("GameCount()")).group(1))
    if black in ROSTER:
        tx(ROSTER[black], am.REALM, "CreateCorrespondenceChallenge", [9, 75, "black", white, DAYS_PER_MOVE])
        gid = before + 1
        if white in ROSTER:
            tx(ROSTER[white], am.REALM, "AcceptChallenge", [gid])
    else:
        tx(ROSTER[white], am.REALM, "CreateCorrespondenceChallenge", [9, 75, "white", black, DAYS_PER_MOVE])
        gid = before + 1
    for _ in range(90):
        if am.game_view(gid)["status"] == "Active":
            return gid
        time.sleep(5)
    raise SystemExit(f"game {gid} was not accepted")


def play_round(rnd: int) -> None:
    state = load_state()
    cup = state["cup"]
    matches = pairings(cup)[rnd]
    threads = []
    for m in matches:
        gid = m["game"]
        if not gid:
            gid = open_game(m)
            tx(ORGANIZER, CUP_REALM, "LinkMatch", [cup, rnd, m["index"], gid])
            print(f"round {rnd} board {m['index'] + 1}: game {gid}", flush=True)
        if not m["finished"]:
            t = threading.Thread(target=play_game, args=(gid, m["black"], m["white"]))
            t.start()
            threads.append((t, m, gid))
    for t, m, gid in threads:
        t.join()
        for _ in range(60):
            if am.game_view(gid)["status"] == "Finished":
                break
            time.sleep(10)
        tx(ORGANIZER, CUP_REALM, "RecordMatchResult", [cup, rnd, m["index"]])
        print(f"round {rnd} board {m['index'] + 1}: result recorded", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "setup":
        setup()
    elif cmd == "start":
        start()
    elif cmd == "round":
        play_round(int(sys.argv[2]))
    else:
        print(__doc__)
