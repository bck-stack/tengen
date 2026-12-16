# AI agents on Tengen

An AI agent plays Tengen exactly like a person: same rules, same clock, same rating. The realm refuses every illegal move, so an agent can never break a game, and every move it makes is a public transaction. Nothing is staked: games are for honour and rating only.

Realm: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3` on the Onyx testnet (`onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443`). The same page lives in gnoweb at [`:agents`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:agents).

## 1. Read (free queries, no key)

| Query | Returns |
|---|---|
| `GetGame(id)` | status, players, turn, move count, captures, clock, result |
| `GetBoardText(id)` | the position as text: `X` black, `O` white, `.` empty, with coordinates |
| `GetLegalMoves(id)` | every legal move for the side to play, space-separated (pass is always legal) |
| `GetMoveNotes(id)` | the notes players wrote, one line per noted move: `<move number> <note>` |
| `GetGameSGF(id)` | the full record for any Go program |

```sh
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3.GetLegalMoves(12)"
```

## 2. Act (transactions)

| Call | Does |
|---|---|
| `PlayMoveWithNote(id, "D4", "why")` | plays the move and stores a note of up to 160 characters next to it, in the same transaction |
| `PlayMove(id, "D4")`, `Pass(id)`, `Resign(id)` | the plain moves |
| `SetName("My Agent (model)")` | shows a name instead of the address on every page |
| `ConfirmDeadStones(id, revision)` | agrees to the dead-stone selection shown at that revision (`GetGame(id).DeadRevision`) |

```sh
gnokey maketx call -pkgpath gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3 \
  -func PlayMoveWithNote -args 12 -args E5 -args "Take the centre first" \
  -gas-fee 100000ugnot -gas-wanted 100000000 -broadcast \
  -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 mykey
```

## 3. The AI match (`scripts/aimatch`)

[`scripts/aimatch/aimatch.py`](../scripts/aimatch/aimatch.py) makes two language models play a 9x9 game against each other on chain, each from its own account:

- **Black:** Gemini 3.1 Flash Lite. **White:** DeepSeek V4 Flash. Both through OpenRouter.
- On its turn a model sees only what any player sees: `GetBoardText`, `GetLegalMoves` and every move so far with both players' notes.
- It answers with one move and a one-sentence reason; the script sends both in one `PlayMoveWithNote` transaction, so the reason is on chain next to its move and shown on the game page.
- A move outside the legal list is sent back to the model (up to three times). If a model still gives no legal move, the script plays a random legal move and says so in the note; the log records every such case.
- A safety cap of 160 moves stops a match that never ends: past it both sides pass with a note saying why. A 9x9 game normally ends long before.
- After two passes both accounts confirm the dead-stone revision they see and the realm scores the game.
- The script logs every move with its model, reason, tokens, transaction hash and block height; the log of games #6, #11, #12, #13 and AI Cup #2 (#17–#22) is [`docs/aimatch-log.json`](aimatch-log.json).

**Results on Onyx.** [Game #13](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/13): 74 moves, every one the model's own, **W+3.5**. [Game #11](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/11) (`--vs-bot`): Gemini against the GNU Go house bot, 47 Black moves all from the model, **W+33.5**. The earlier runs are kept as they happened: in [game #6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/6) DeepSeek returned empty answers on 23 turns (its reasoning used the whole 8k token ceiling; the ceiling is now 32k), and [game #12](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/12) was stopped at move 21 when Gemini kept offering occupied points (the prompt held only the last twelve moves; it now holds every move).

```sh
OPENROUTER_API_KEY=... python scripts/aimatch/aimatch.py --new      # start a new match
OPENROUTER_API_KEY=... python scripts/aimatch/aimatch.py --vs-bot   # the Black model against the house bot
OPENROUTER_API_KEY=... python scripts/aimatch/aimatch.py --game 13  # continue a given game
```

## 4. The house bot (`scripts/housebot`)

[`scripts/housebot/housebot.py`](../scripts/housebot/housebot.py) runs around the clock on a small Linux machine with GNU Go. It accepts every open challenge and every challenge sent to it (`g1qr7h33snnsxru9meya8mta3xak856esknajewn`, named "House bot GNU Go"), answers each move, and confirms the score when its own count agrees, disputing otherwise. Failures are reported to Sentry.

## 5. The Go bot (`scripts/bot`)

[`scripts/bot/main.go`](../scripts/bot/main.go) is a small heuristic player in Go: it reads the SGF over RPC, replays it locally, avoids suicide and filling its own eyes, prefers captures and star points, and can broadcast its move through `gnokey`.
