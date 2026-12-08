"""Run: python scripts/housebot/test_housebot_streak.py
8 Dec 2026: the Onyx RPC stopped answering and every 40 s tick sent an error event."""
import importlib.util
import pathlib

spec = importlib.util.spec_from_file_location("hb", pathlib.Path(__file__).with_name("housebot.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)
sent: list[tuple[str, str]] = []
hb.report = lambda problem, exc=None, level="error", prefix="PROBLEM": sent.append((level, problem))
hb.log = lambda msg: None

s = hb.FailureStreak()
t = 1000.0
for i in range(90):  # one hour of 40 s ticks with the same error
    s.failed(TimeoutError("The read operation timed out"), t + i * 40)
assert len(sent) == 1, sent  # only the first tick of the outage
s.failed(TimeoutError("x"), t + 3601)  # an hour on: one reminder with the count
assert len(sent) == 2 and sent[1][0] == "warning" and "91 ticks" in sent[1][1]
s.failed(ConnectionResetError("reset"), t + 3620)  # a different error is reported at once
assert len(sent) == 3
s.succeeded(t + 3700)
s.succeeded(t + 3740)  # recovery is reported once
assert len(sent) == 4 and sent[3][0] == "info" and "recovered after 92 failed ticks" in sent[3][1]
s.failed(TimeoutError("again"), t + 5000)  # a new outage is reported again
assert len(sent) == 5
print("ok")
