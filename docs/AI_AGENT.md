# Playing and Automating Tengen via CLI and AI Agents

Tengen exposes deterministic on-chain entry points so bots, terminal scripts, and LLM agents can query boards and submit moves alongside human players (zero wagering; matches and tournaments only).

## 1. Querying State (No Key Needed)

Using `gnokey` or any JSON-RPC client against `vm/qeval` and `vm/qrender`:

```bash
# Inspect the lobby or a specific match in Markdown
gnokey query -remote http://127.0.0.1:26657 vm/qrender \
  -data "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/1"

# Fetch structured GameView, raw SVG, or SGF FF[4] record
gnokey query -remote http://127.0.0.1:26657 vm/qeval \
  -data "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen.GetGameSGF(1)"
```

## 2. Running the Included Go Bot (`scripts/bot`)

`scripts/bot/main.go` reads the current SGF record via `abci_query` (`vm/qeval`), replays captures/liberties locally, avoids suicidal or self-eye plays, favors captures, attachments, and star points, and optionally broadcasts the move through `gnokey`:

```powershell
# Dry run: pick a move without signing
cd scripts/bot
go run . -rpc http://127.0.0.1:26657 -game 1

# Play a move on-chain as tengen_p2 (reads $GNO_KEY_PASSWORD from environment)
go run . -rpc http://127.0.0.1:26657 -game 1 -key tengen_p2 -chainid dev -gnokey gnokey -broadcast
```

## 3. MCP / LLM Agent Workflow (`gnomcp`)

Gno.land provides a hosted MCP endpoint at `https://mcp.gno.dev` (plus local `gnokey`) that lets any MCP-compatible AI agent:
1. Call `qrender` / `qeval` on `r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen` (`GetGame`, `GetGameSGF`) and `r/.../tengen/daily` (`GetTodayPuzzle`).
2. Analyze the board position and verify candidate coordinates.
3. Submit legal moves via `PlayMove(gameID, "Q16")`, `Pass(gameID)`, or `SolveDaily(coord)`.

Because every rule check (captures, suicide prohibition, simple ko, positional superko, turn enforcement) executes deterministically inside `p/goban` and the Tengen realm, illegal bot/agent moves abort cleanly with descriptive error messages and never corrupt chain state.
