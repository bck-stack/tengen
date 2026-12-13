"""Run: python scripts/housebot/test_housebot_rpc_failover.py
11 Dec 2026: the official Onyx RPC timed out while another operator's RPC (AviaOne) answered the
same realm in 0.4 s. After an RPC-level failure the next try goes to the next RPC in the list."""
import importlib.util
import json
import os
import pathlib
import types
import urllib.error

os.environ["TENGEN_RPC"] = "https://official:443"
os.environ["TENGEN_RPC_FALLBACKS"] = "https://fallback:443, https://official:443"
spec = importlib.util.spec_from_file_location("hb", pathlib.Path(__file__).with_name("housebot.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)
logs: list[str] = []
sent: list[tuple[str, str]] = []
hb.log = logs.append
hb.report = lambda problem, exc=None, level="error", prefix="PROBLEM", rpc_url=None, fingerprint=None: sent.append((level, problem, fingerprint))
hb.time = types.SimpleNamespace(sleep=lambda s: None)
hb.PASSWORD = "pw"

# The list keeps the official RPC first and drops the duplicate.
assert hb.RPCS == ["https://official:443", "https://fallback:443"], hb.RPCS
assert hb.rpc() == "https://official:443"

# A timeout, a dropped connection and a load-balancer page are RPC failures; a realm error is not.
assert isinstance(TimeoutError("read timed out"), hb.RPC_ERRORS)
assert isinstance(urllib.error.URLError("refused"), hb.RPC_ERRORS)
try:
    json.loads("<html>502 Bad Gateway</html>")
except json.JSONDecodeError as exc:
    assert isinstance(exc, hb.RPC_ERRORS)
assert not isinstance(RuntimeError("vm/qeval: tengen: no such game"), hb.RPC_ERRORS)

# A read that fails on every RPC fails, after one try on each (an outage: the tick fails).
seen: list[str] = []


def fake_urlopen(req, timeout):
    seen.append(req.full_url)
    raise TimeoutError("The read operation timed out")


hb.urllib.request.urlopen = fake_urlopen
try:
    hb.qeval("GameCount()")
    raise AssertionError("expected TimeoutError")
except TimeoutError:
    hb.switch_rpc("TimeoutError: The read operation timed out")
assert seen == ["https://official:443", "https://fallback:443"], seen
assert hb.rpc() == "https://official:443"
assert sent == []  # nothing answered: no failover warning, the tick's own report covers it

# A transaction goes out through the current RPC; a transient failure moves to the next one.
cmds: list[list[str]] = []
TIMEOUT = b"Enter password.\nData: RPC error -32603 - Internal error: request timeout\n"


def fake_run(cmd, **kw):
    cmds.append(cmd)
    return types.SimpleNamespace(stdout=TIMEOUT, stderr=b"")


hb.subprocess = types.SimpleNamespace(run=fake_run)
assert hb.send("PlayMove", [22, "J8"], landed=lambda: False) is False
assert cmds[-1][cmds[-1].index("-remote") + 1] == "https://official:443"
assert hb.rpc() == "https://fallback:443"  # a transient failure moves the next try on

# A realm refusal is not the RPC's fault: no switch.
hb.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout=b"Data: tengen: illegal move\n", stderr=b""))
assert hb.send("PlayMove", [22, "J8"]) is False
assert hb.rpc() == "https://fallback:443"

# 11 Dec 08:45 UTC: a JSON-RPC error envelope (no "result") is the RPC's failure, with its body.
import io


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


hb.urllib.request.urlopen = lambda req, timeout: _Resp(b'{"jsonrpc":"2.0","id":1,"error":{"code":-32603,"message":"Internal error","data":"request timeout"}}')
try:
    hb.qeval("GetGame(3)")
    raise AssertionError("expected RpcError")
except hb.RpcError as exc:
    assert isinstance(exc, hb.RPC_ERRORS)
    assert "answered without a result" in str(exc) and "request timeout" in str(exc), str(exc)

# 12 Dec 11:16:31 UTC: AviaOne answered -32600 "i/o timeout" once; the official RPC was in an
# outage. With five RPCs the same read moves on at once and the tick does not fail.
hb.RPCS = ["https://rpc.onyx-1.gno.aviaone.com:443", "https://gnoland-testnet-rpc.itrocket.net:443", "https://rpc.onyx.testnets.gno.land:443"]
hb._rpc_index = 0
sent.clear()
seen.clear()
AVIAONE_1116 = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32600,"message":"Invalid Request","data":"read tcp 116.202.156.139:26757->116.202.156.139:44784: i/o timeout"}}'
OK = b'{"jsonrpc":"2.0","id":1,"result":{"response":{"ResponseBase":{"Error":null,"Data":"KDI0IHVpbnQ2NCk="}}}}'


def first_fails(req, timeout):
    seen.append(req.full_url)
    return _Resp(AVIAONE_1116 if "aviaone" in req.full_url else OK)


hb.urllib.request.urlopen = first_fails
assert hb.qeval("GameCount()") == "(24 uint64)"
assert seen == ["https://rpc.onyx-1.gno.aviaone.com:443", "https://gnoland-testnet-rpc.itrocket.net:443"], seen
assert hb.rpc() == "https://gnoland-testnet-rpc.itrocket.net:443"  # stays on the RPC that answered
assert len(sent) == 1 and sent[0][0] == "warning", sent
assert "rpc.onyx-1.gno.aviaone.com:443 failed on a read (RpcError" in sent[0][1], sent[0][1]
assert "gnoland-testnet-rpc.itrocket.net:443 answered" in sent[0][1]
assert sent[0][2] == ["rpc-failover", "rpc.onyx-1.gno.aviaone.com:443"]  # one group per RPC, whatever the port in the text

# The next read starts on the RPC that answered: no second try on AviaOne.
seen.clear()
assert hb.qeval("GameCount()") == "(24 uint64)"
assert seen == ["https://gnoland-testnet-rpc.itrocket.net:443"]

# 13 Dec: ITRocket and Hazen answered urllib's default User-Agent with 403. Every read names the bot.
agents: list[str] = []


def record_agent(req, timeout):
    agents.append(req.get_header("User-agent"))
    return _Resp(OK)


hb.urllib.request.urlopen = record_agent
assert hb.qeval("GameCount()") == "(24 uint64)"
assert agents == [hb.USER_AGENT] and agents[0].startswith("tengen-housebot/"), agents

# One RPC configured: switching does nothing.
hb.RPCS = ["https://official:443"]
hb._rpc_index = 0
hb.switch_rpc("x")
assert hb.rpc() == "https://official:443"
print("ok")
