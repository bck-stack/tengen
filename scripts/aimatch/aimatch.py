"""Two language models play a 9x9 game of Go against each other on Tengen, on chain.

Each model has its own Gno.land account. On its turn a model sees what any player sees:
the board as text (GetBoardText), the legal moves (GetLegalMoves) and the recent moves
with the notes both players wrote. It answers with one move and a one-line reason, and the
script sends both in a single transaction: PlayMoveWithNote(game, move, reason). The realm
refuses anything illegal, so a model can never break the game.

Usage:
    python scripts/aimatch/aimatch.py            # continue the last match (or start one if none)
    python scripts/aimatch/aimatch.py --new      # start a new match
    python scripts/aimatch/aimatch.py --vs-bot   # the Black model against the house bot
    python scripts/aimatch/aimatch.py --game 13  # continue a given game

Environment: OPENROUTER_API_KEY (or OPENROUTER_ENV_FILE pointing at a file that holds it);
the two key passwords come from tengen/.env (GNO_AI1_PASSWORD, GNO_AI2_PASSWORD).
Every move is logged to docs/aimatch-log.json: model, move, reason, transaction hash, height.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GNOKEY = str(Path.home() / ".gno" / "bin" / ("gnokey.exe" if os.name == "nt" else "gnokey"))
REMOTE = "https://rpc.onyx.testnets.gno.land:443"
CHAIN = "onyx-1"
REALM = "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3"
LOG_PATH = ROOT / "docs" / "aimatch-log.json"
MAX_PLIES = 160  # a 9x9 game rarely needs more; past it both sides are asked to pass
MATCH_CAP = 160  # safety cap: past it both sides pass, so a match always ends
# Measured on OpenRouter (6 Dec 2026): DeepSeek V4 Flash thinks for 10k-18k tokens per move and the
# providers ignore a separate reasoning cap, so any ceiling of 8k left the answer empty. 32k leaves room.
MAX_TOKENS = 32000

PLAYERS = {
    "B": {"key": "tengen_ai1", "pw_var": "GNO_AI1_PASSWORD", "addr_var": "GNO_AI1_ADDRESS",
          "model": "google/gemini-3.1-flash-lite", "name": "Gemini Flash Lite AI"},
    "W": {"key": "tengen_ai2", "pw_var": "GNO_AI2_PASSWORD", "addr_var": "GNO_AI2_ADDRESS",
          "model": "deepseek/deepseek-v4-flash", "name": "DeepSeek V4 Flash AI"},
}


def env_value(path: Path, name: str) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    raise SystemExit(f"{name} missing in {path}")


TENGEN_ENV = ROOT / ".env"
for side in PLAYERS.values():
    side["pw"] = env_value(TENGEN_ENV, side["pw_var"])
    side["addr"] = env_value(TENGEN_ENV, side["addr_var"])
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY") or env_value(
    Path(os.environ.get("OPENROUTER_ENV_FILE", "")), "OPENROUTER_API_KEY")
LOG: list[dict] = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []


def save() -> None:
    LOG_PATH.write_text(json.dumps(LOG, indent=2) + "\n", encoding="utf-8")


def qeval(expr: str) -> str:
    for _ in range(5):
        out = subprocess.run([GNOKEY, "query", "vm/qeval", "--data", f"{REALM}.{expr}", "-remote", REMOTE],
                             capture_output=True, text=True, timeout=60)
        if "data:" in out.stdout:
            return out.stdout.split("data:", 1)[1].strip()
        time.sleep(3)
    raise SystemExit(f"query failed: {expr}")


def qstring(expr: str) -> str:
    raw = qeval(expr)
    m = re.match(r'^\("(.*)" string\)$', raw, re.S)
    return json.loads('"' + m.group(1) + '"') if m else raw


def game_view(gid: int) -> dict:
    raw = qeval(f"GetGame({gid})")
    status = re.search(r'\("(Open|Active|Scoring|Finished)" string\)', raw)
    turn = re.search(r'\("(Black|White)" string\)', raw)
    ints = [int(x) for x in re.findall(r"\((-?\d+) (?:int|int64|uint64)\)", raw)]
    # GameView: ID, Size, KomiTenths, TimeoutBlocks, TimeoutSeconds, LastMoveUnix, MoveCount,
    # BlackCaptures, WhiteCaptures, CreatedBlock, LastMoveBlock, DeadRevision, MaxMoves (in order).
    return {"status": status.group(1) if status else "?", "turn": turn.group(1)[0] if turn else "?",
            "moves": ints[6] if len(ints) > 6 else 0, "revision": ints[11] if len(ints) > 11 else 0,
            "raw": raw}


def call(side: str, func: str, args: list, gas: int = 60_000_000) -> dict:
    p = PLAYERS[side]
    cmd = [GNOKEY, "maketx", "call", "-pkgpath", REALM, "-func", func]
    for a in args:
        cmd += ["-args", str(a)]
    cmd += ["-gas-fee", f"{gas // 1000 + 1}ugnot", "-gas-wanted", str(gas), "-insecure-password-stdin",
            "-broadcast", "-chainid", CHAIN, "-remote", REMOTE, p["key"]]
    text = ""
    for _ in range(6):
        out = subprocess.run(cmd, input=(p["pw"] + "\n").encode(), capture_output=True, timeout=180)
        text = (out.stdout + out.stderr).decode("utf-8", "replace").replace(p["pw"], "***")
        if "OK!" in text:
            tx = re.search(r"TX HASH:\s+(\S+)", text)
            height = re.search(r"HEIGHT:\s+(\d+)", text)
            return {"tx_hash": tx.group(1) if tx else None, "height": int(height.group(1)) if height else None}
        # A node behind the load balancer can lag a block: wait and try again.
        time.sleep(5)
    raise SystemExit(f"{func} {args} failed: {text[-800:]}")


def parse_answer(content: str) -> dict:
    """The model's {"move", "reason"} answer. Models sometimes stop before the closing brace
    (game #22, 9 Dec: '{"move":"E4","reason":"..."' three times), so a move and a reason that
    are there are read even when the JSON is not complete."""
    m = re.search(r"\{.*\}", content, re.S)
    if m:
        try:
            ans = json.loads(m.group(0))
            if isinstance(ans, dict) and ans.get("move"):
                return ans
        except json.JSONDecodeError:
            pass
    mv = re.search(r'"move"\s*:\s*"([^"]+)"', content)
    if not mv:
        return {}
    rs = re.search(r'"reason"\s*:\s*"((?:[^"\\]|\\.)*)', content)
    return {"move": mv.group(1), "reason": rs.group(1) if rs else ""}


def ask_model(side: str, board: str, legal: list[str], history: str, plies: int) -> tuple[str, str, int]:
    p = PLAYERS[side]
    colour = "Black (X)" if side == "B" else "White (O)"
    late = plies >= MAX_PLIES
    prompt = (
        f"You are playing Go on a 9x9 board as {colour}. Chinese area scoring, komi 7.5 for White. "
        f"The game is scored as the board stands after move {MATCH_CAP} (this is move {plies + 1}). "
        "The game is played on a blockchain: your move and your reason are public and permanent.\n\n"
        f"Board (X black, O white, . empty):\n{board}\n"
        f"Recent moves (with the players' notes):\n{history or '(none yet)'}\n\n"
        f"Legal moves now: {' '.join(legal)} (PASS is always legal).\n\n"
        + ("The game is long: pass unless a move clearly changes the score.\n" if late else
           "Pass only when every remaining move gains nothing; two passes in a row end the game.\n")
        + 'Answer with JSON only: {"move": "<one legal move or PASS>", "reason": "<one sentence, at most 120 characters, why this move>"}'
    )
    body = json.dumps({"model": p["model"], "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.4, "max_tokens": MAX_TOKENS}).encode()
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body, headers={
        "Authorization": f"Bearer {OPENROUTER_KEY}", "Content-Type": "application/json",
        "X-Title": "Tengen AI match"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.load(r)
            choice = data["choices"][0]
            content = choice["message"]["content"] or ""
            tokens = int(data.get("usage", {}).get("total_tokens", 0))
            ans = parse_answer(content)
            move = str(ans.get("move", "")).strip().upper()
            if not content.strip():
                # An empty answer says nothing by itself; keep why the provider stopped.
                print(f"  {side} attempt {attempt + 1}: empty answer (finish_reason={choice.get('finish_reason')!r}, "
                      f"native={choice.get('native_finish_reason')!r}, completion_tokens={data.get('usage', {}).get('completion_tokens')})", flush=True)
            reason = re.sub(r"\s+", " ", str(ans.get("reason", ""))).strip()[:150]
            if move == "PASS" or move in legal:
                return move, reason or "No reason given.", tokens
            print(f"  {side} attempt {attempt + 1}: {move!r} is not legal (answer: {content[:120]!r})", flush=True)
            body = json.dumps({"model": p["model"], "messages": [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": content},
                {"role": "user", "content": f"{move or 'That'} is not a legal move here: the point is taken or the move is not on the list. "
                 f"Pick exactly one of these: {' '.join(legal)} (or PASS). JSON only."}],
                "temperature": 0.4, "max_tokens": MAX_TOKENS}).encode()
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body, headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}", "Content-Type": "application/json",
                "X-Title": "Tengen AI match"})
        except Exception as exc:  # noqa: BLE001 - network or provider hiccup: try again
            print(f"  model error ({exc}); retrying", flush=True)
            time.sleep(5)
    move = random.choice(legal) if legal else "PASS"
    return move, "The model gave no legal move three times; the match script played a random legal move.", 0


def history_text(gid: int, sgf_moves: list[str]) -> str:
    notes = {}
    for line in qstring(f"GetMoveNotes({gid})").splitlines():
        n, _, text = line.partition(" ")
        if n.isdigit():
            notes[int(n)] = text
    # Every move, not only the recent ones: with the last twelve only, Gemini Flash Lite took the
    # older stones for empty points and offered them (measured 6 Dec 2026: 0 of 5 legal; all moves: 5 of 5).
    start = 0
    rows = []
    for i in range(start, len(sgf_moves)):
        colour = "Black" if i % 2 == 0 else "White"
        rows.append(f"{i + 1}. {colour} {sgf_moves[i]}" + (f": {notes[i + 1]}" if i + 1 in notes else ""))
    return "\n".join(rows)


def moves_from_sgf(gid: int) -> list[str]:
    sgf = qstring(f"GetGameSGF({gid})")
    cols = "ABCDEFGHJ"
    out = []
    for colour, pt in re.findall(r";([BW])\[([a-s]{0,2})\]", sgf):
        if pt == "" or pt == "tt":
            out.append("PASS")
        else:
            out.append(f"{cols[ord(pt[0]) - 97]}{9 - (ord(pt[1]) - 97)}")
    return out


HOUSE_BOT = "g1qr7h33snnsxru9meya8mta3xak856esknajewn"


def main() -> None:
    # --vs-bot: the Black model plays the GNU Go house bot, which accepts and answers by itself.
    vs_bot = "--vs-bot" in sys.argv
    models = ("B",) if vs_bot else ("B", "W")
    gid = None
    if "--game" in sys.argv:
        gid = int(sys.argv[sys.argv.index("--game") + 1])
    elif LOG and not vs_bot and "--new" not in sys.argv:
        gid = LOG[-1]["game"]
    if gid is None and vs_bot:
        before = int(re.search(r"\((\d+) uint64\)", qeval("GameCount()")).group(1))
        call("B", "CreateChallenge", [9, 75, "black", HOUSE_BOT, 1440])
        gid = before + 1
        for _ in range(60):
            if game_view(gid)["status"] == "Active":
                break
            time.sleep(5)
        print(f"game {gid} started against the house bot", flush=True)
    if gid is None:
        for side in ("B", "W"):
            call(side, "SetName", [PLAYERS[side]["name"]])
        before = int(re.search(r"\((\d+) uint64\)", qeval("GameCount()")).group(1))
        call("B", "CreateChallenge", [9, 75, "black", PLAYERS["W"]["addr"], 1440])
        gid = before + 1
        call("W", "AcceptChallenge", [gid])
        print(f"game {gid} started", flush=True)

    confirmed: set[tuple[str, int]] = set()
    while True:
        view = game_view(gid)
        if view["status"] == "Finished":
            print(f"game {gid} finished: {view['raw'][-200:]}", flush=True)
            break
        if view["status"] == "Scoring":
            for side in models:
                v = game_view(gid)
                if v["status"] != "Scoring":
                    break
                if (side, v["revision"]) in confirmed:
                    continue
                try:
                    res = call(side, "ConfirmDeadStones", [gid, v["revision"]])
                    confirmed.add((side, v["revision"]))
                    LOG.append({"game": gid, "side": side, "model": PLAYERS[side]["model"], "move": "confirm",
                                "reason": "Agrees to score the final position", **res})
                    save()
                except SystemExit as exc:
                    print(f"  confirm by {side} not accepted yet: {str(exc)[:120]}", flush=True)
                time.sleep(4)
            if vs_bot:
                time.sleep(15)  # the bot confirms, or disputes and play resumes
            continue
        side = view["turn"]
        if side not in models:
            time.sleep(5)  # the house bot's turn: it answers by itself
            continue
        moves = moves_from_sgf(gid)
        if len(moves) >= MATCH_CAP:
            # Each stored move locks testnet GNOT as storage deposit and the faucet needs a
            # person, so the match stops at MATCH_CAP moves: both sides pass and the realm
            # scores the board as it stands. The note says so on chain.
            move, reason, tokens = "PASS", f"The match has reached its {MATCH_CAP}-move cap; passing so the chain scores the board.", 0
        else:
            board = qstring(f"GetBoardText({gid})")
            legal = qstring(f"GetLegalMoves({gid})").split()
            move, reason, tokens = ask_model(side, board, legal, history_text(gid, moves), len(moves))
        res = call(side, "PlayMoveWithNote", [gid, move, reason[:150]])
        LOG.append({"game": gid, "ply": len(moves) + 1, "side": side, "model": PLAYERS[side]["model"],
                    "move": move, "reason": reason, "tokens": tokens, **res})
        save()
        print(f"{len(moves) + 1:3d} {side} {move:5s} {reason}", flush=True)
        # Wait until a node shows the move before reading the board again.
        for _ in range(10):
            if game_view(gid)["moves"] > len(moves) or game_view(gid)["status"] != "Active":
                break
            time.sleep(2)


if __name__ == "__main__":
    main()
