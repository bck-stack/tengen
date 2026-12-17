"""Run: python scripts/housebot/test_housebot_budget.py
Mainnet budget: above the reserve the bot plays as always; below it, its next move carries the
goodbye note and it resigns; with almost nothing left it leaves new challenges open."""
import importlib.util
import math
import pathlib
import types

spec = importlib.util.spec_from_file_location("hb", pathlib.Path(__file__).with_name("housebot.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)
real_send = hb.send
calls: list[tuple] = []
state = {"balance": 5_000_000, "notes": "", "move": "E5", "sent_ok": True}
hb.BOT_ADDR = "bot"
hb.log = lambda m: None
hb.bot_balance_ugnot = lambda: state["balance"]
hb.qeval = lambda expr: state["notes"]
hb.gnugo = lambda game, cmds: [state["move"]]


def fake_send(func, args, landed=None):
    calls.append((func, *args))
    return state["sent_ok"]


hb.send = fake_send


def run(status="Active", turn="Black", opponent="bot", **kw):
    state.update({"balance": 5_000_000, "notes": "", "move": "E5", "sent_ok": True}, **kw)
    calls.clear()
    hb.handle({"id": 1, "creator": "judge", "opponent": opponent, "black": "bot" if status != "Open" else "", "white": "judge",
               "size": 9, "komi_tenths": 75, "status": status, "turn": turn, "moves": 4, "agreed_black": False, "agreed_white": False, "revision": 0})
    return list(calls)


assert len(hb.FAREWELL) <= 160  # MaxNoteRunes in the realm

# Testnet (both settings 0): the balance is never a reason to stop.
assert run(balance=0) == [("PlayMove", 1, "E5")]
assert run(status="Open", balance=0) == [("AcceptChallenge", 1)]

hb.RESERVE_UGNOT, hb.ACCEPT_MIN_UGNOT = 1_500_000, 500_000
assert run() == [("PlayMove", 1, "E5")]
assert run(balance=1_499_999) == [("PlayMoveWithNote", 1, "E5", hb.FAREWELL), ("Resign", 1)]
assert run(balance=1_400_000, sent_ok=False) == [("PlayMoveWithNote", 1, "E5", hb.FAREWELL)]
assert run(balance=1_400_000, move="PASS") == [("Pass", 1)]
assert run(balance=1_400_000, move="resign") == [("Resign", 1)]
# Not the bot's turn: wait, unless the goodbye is already on the board.
assert run(balance=1_400_000, turn="White") == []
assert run(balance=1_400_000, turn="White", notes=f'("4\\t{hb.FAREWELL}" string)') == [("Resign", 1)]
# New challenges: accepted inside the reserve (they get the goodbye), not below the minimum.
assert run(status="Open", balance=1_000_000) == [("AcceptChallenge", 1)]
assert run(status="Open", balance=499_999) == []

# The fee follows the simulation, never above the flat one; without a simulation, the flat one.
cmds: list[list[str]] = []


def fake_run(cmd, **kw):
    cmds.append(cmd)
    out = state["sim"] if "only" in cmd else b"OK!\nHEIGHT:     7\n"
    return types.SimpleNamespace(stdout=out, stderr=b"")


hb.subprocess = types.SimpleNamespace(run=fake_run)
hb.PASSWORD = "pw"
for sim, gas in ((b"GAS USED:   20000000\n", 26_000_000), (b"GAS USED:   12345678\n", 16_049_381), (b"GAS USED:   110000000\n", 120_000_000), (b"error\n", 120_000_000)):
    state["sim"] = sim
    cmds.clear()
    assert real_send("PlayMove", [1, "E5"]) is True
    assert len(cmds) == 2 and "only" not in cmds[1]
    assert cmds[1][cmds[1].index("-gas-wanted") + 1] == str(gas)
    # Rounded up: one ugnot short and the chain answers "insufficient fee error".
    assert cmds[1][cmds[1].index("-gas-fee") + 1] == f"{math.ceil(gas / 1000)}ugnot"
hb.RESERVE_UGNOT = 0
cmds.clear()
assert real_send("PlayMove", [1, "E5"]) is True
assert len(cmds) == 1 and "120000ugnot" in cmds[0] and "120000000" in cmds[0]
print("ok")
