"""Run: python scripts/housebot/test_housebot_timeout.py
9 Dec 2026: the RPC answered "request timeout" for PlayMove [22, 'J8'] although the move was
committed; the bot reported it as "not sent". It now reads the game back before alarming."""
import importlib.util
import pathlib
import types

spec = importlib.util.spec_from_file_location("hb", pathlib.Path(__file__).with_name("housebot.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)
sent: list[tuple[str, str]] = []
logs: list[str] = []
hb.report = lambda problem, exc=None, level="error", prefix="PROBLEM": sent.append((level, problem))
hb.log = logs.append
hb.time = types.SimpleNamespace(sleep=lambda s: None)
TIMEOUT = b"Enter password.\nData: RPC error -32603 - Internal error: request timeout\n"
hb.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout=TIMEOUT, stderr=b""))
hb.PASSWORD = "pw"

# The move landed: no alarm, the call counts as sent.
assert hb.send("PlayMove", [22, "J8"], landed=lambda: True) is True
assert sent == [] and "committed" in logs[-1], (sent, logs)

# The move is really missing: the warning is sent as before.
assert hb.send("PlayMove", [22, "J8"], landed=lambda: False) is False
assert len(sent) == 1 and sent[0][0] == "warning" and "not sent" in sent[0][1]

# Reading the chain fails too: report, do not hide it.
def boom():
    raise TimeoutError("read timed out")
assert hb.send("PlayMove", [22, "J8"], landed=boom) is False
assert len(sent) == 2

# Without a check (an older caller), behaviour is unchanged.
assert hb.send("PlayMove", [22, "J8"]) is False
assert len(sent) == 3
print("ok")
