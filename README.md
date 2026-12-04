# Tengen — A Correspondence Go Server That Can Never Go Offline

> *"Go, in Go, on Gno."* (Tengen = the center point of a Go board.)

Online Go servers go down, lose archives, and shut off ratings when hosting stops. **Tengen** puts the 4,000-year-old board game Go (Weiqi / Baduk) on Gno.land as permanent correspondence infrastructure: every move is an on-chain transaction, day-long correspondence clocks or fast block clocks run deterministically on-chain, the board renders itself directly inside `gnoweb` as SVG, and completed SGF game records live on-chain forever.

---

## For the Judges

- **What it is:**
  - `gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban` — Pure stateless Go rules engine (`9x9`, `13x13`, `19x19`), verified against **110 public-domain 19th-century Shusaku master games** replayed move-by-move in tests, with stone conservation and Zobrist-hash consistency checked at the end of every game (`70` tests in `p/goban`).
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen` — Correspondence Go (`1–30` days/move) and block-timed matches, dead-stone agreement, Elo ladder (`1500` start, `K=32`), shareable SVG position cards (`:svg/<id>`), and `"Challenge Me"` links (`:challenge/<addr>`).
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily` — Daily life-and-death tsumego realm importing `goban`, with UTC daily rotation and solver streaks.
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup` — Free-entry Round-Robin and Swiss tournaments importing both `goban` and `r/tengen`, computing pairings, standings, and SOS tiebreaks on-chain.
  - **Optional clients:** Static single-file RPC + Adena web board ([web/index.html](web/index.html)) and CLI/RPC demo bot ([scripts/bot/main.go](scripts/bot/main.go), [docs/AI_AGENT.md](docs/AI_AGENT.md)).

- **Live on the Onyx testnet (`onyx-1`), no install needed:**
  - Lobby: [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen)
  - Daily tsumego: [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily) · Tournaments: [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup)
  - Engine source on-chain: [https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban)
  - Explorer: [gnoscan realm page](https://gnoscan.io/realms/details?path=gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen&chainId=onyx-1)
  - **Played on-chain:** 8 games (full game with dead-stone agreement and area scoring, capture and resignation, block-clock timeout, dispute and resume, a 55-move 19x19 correspondence game played to resignation) and a complete 3-player round-robin cup, each step a real transaction. Every game and its final transaction: [`docs/TESTNET.md`](docs/TESTNET.md).

- **Try it:** open the live lobby above; replay game #5, a 55-move 19x19 correspondence game won by resignation ([`:game/5`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/5)); or accept game #9, an open 9x9 challenge, from any Adena account on `onyx-1` ([`:game/9`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/9)). [`web/index.html`](web/index.html) connects to the testnet by default.
- **Run locally (`gnodev` + `gnoweb`):**
  ```sh
  gnodev local ./p/goban ./r/tengen ./r/daily ./r/cup
  ```
  Then open **http://127.0.0.1:8888/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen** in your browser.
  - Create a correspondence challenge (`CreateCorrespondenceChallenge`) or block-timed match (`CreateChallenge`).
  - Play on the one-click 9x9 grid or `PlayMove` form, share `:svg/<id>` or `:challenge/<addr>`, solve today's puzzle in **Daily Tsumego**, or join a tournament in **Tournaments (`r/cup`)**.
  - Or open [`web/index.html`](web/index.html) in a browser to click intersections on `9x9`, `13x13`, or `19x19` over JSON-RPC (`vm/qeval` / `vm/qrender`) with Adena or `gnokey`.

- **Test Suite Output:**
  ```sh
  gno lint ./...
  gno test ./...
  # ok .\p\goban  (70 tests: rules, ko/superko, scoring, SGF, SVG, 110 replayed Shusaku games with invariants)
  # ok .\r\tengen (28 tests + 1 E2E filetest: permissions, clocks, scoring phase, Elo, rendering)
  # ok .\r\daily  (11 tests: all 14 puzzles, rotation, one answer per day, streaks)
  # ok .\r\cup    (16 tests: round-robin, Swiss, byes, SOS, game-linking integrity)
  ```

---

## Screenshots (`gnoweb`, Onyx testnet, 4 Dec 2026)

### Tengen Lobby & Elo Ladder
![Tengen Lobby](docs/screenshots/lobby.png)

### Game #5: a 55-move 19x19 Correspondence Game, Final Board and Move History
![Tengen Game Board](docs/screenshots/game-board.png)

### Daily Tsumego Challenge
![Daily Tsumego](docs/screenshots/daily-tsumego.png)

---

## Guarantees

The smart contracts enforce the following invariants by construction:

1. **Illegal moves cannot be recorded:** Out-of-bounds points, occupied intersections, suicidal plays, simple ko recaptures, positional superko board-state repetitions, and out-of-turn moves abort cleanly.
2. **Finished games, cups, and ratings are immutable:** Nobody (including the deployer) can alter a completed game's result, move history, tournament bracket, or a player's Elo rating — no admin override functions exist.
3. **Correspondence and fast clocks always settle:** Any active or scoring-phase match whose opponent exceeds `daysPerMove` (`CreateCorrespondenceChallenge`) or `timeoutBlocks` (`CreateChallenge`) can be resolved permissionlessly via `ClaimTimeout`. The scoring-phase clock starts at the second pass and marking stones does not reset it, so nobody can stall a finished game: if it runs out and exactly one player confirmed the current marking, that player wins on time; otherwise the board is scored as it stands.
4. **Deterministic on-chain scoring:** After two consecutive passes, both players mark dead groups and confirm; `goban.ScoreChinese` computes the final area score with komi directly from the agreed board state (or either player can click **Dispute & Resume** to continue play).
5. **Standard SGF export & shareable SVG cards:** Every match exports SGF FF[4] (`:sgf/<id>` / `GetGameSGF`) for Sabaki or OGS, plus a rich shareable position card (`:svg/<id>`) and player invite link (`:challenge/<addr>`).
6. **Tournament results come from real tournament games:** `LinkMatch` only accepts a game between the paired players in the paired colors, created after the cup started, on the cup's board size, komi and correspondence clock; a pairing's game cannot be swapped once linked, and one game cannot count for two pairings.
7. **One daily answer:** each address gets one answer per UTC day for the daily tsumego; a wrong answer ends the streak, an illegal move is rejected without using the answer.
8. **Honor & rating only:** Zero wagering, zero entry fees, and zero prize pooling.

---

## Architecture

```mermaid
flowchart TD
    goban["p/goban (Pure Stateless Go Engine)<br/>9x9 / 13x13 / 19x19 · Capture · Ko & Superko<br/>Chinese Scoring · SGF FF[4] · SVG Renderer"]
    tengen["r/tengen (Correspondence Match & Ladder Realm)<br/>Day & Block Clocks · Dead-Stone Agreement<br/>Elo Ladder · Shareable SVG Cards & Challenge Links"]
    daily["r/tengen/daily (Daily Tsumego Realm)<br/>Curated Public-Domain Puzzles<br/>On-Chain Verification · Solver Streaks"]
    cup["r/tengen/cup (Tournaments Realm)<br/>Round-Robin & Swiss Pairings<br/>Live Standings & SOS Tiebreaks"]
    clients["gnoweb · web/index.html (RPC + Adena) · scripts/bot (gnokey)"]

    tengen -->|imports| goban
    daily -->|imports| goban
    cup -->|imports| goban
    cup -->|reads GameView| tengen
    clients -->|Render / QEval / MsgCall| tengen
    clients -->|Render / MsgCall| daily
    clients -->|Render / MsgCall| cup
```

### Importing `goban` and `tengen` from Other Realms

Both `p/goban` (pure rules engine) and `r/tengen` (`GetGame`, `GetGameSGF`, `GetGameSVG`, `RealmLink`) are designed for composition — `r/tengen/daily` imports `goban`, and `r/tengen/cup` imports both `goban` and `tengen`:

```go
import (
    "gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban"
    "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen"
)

gv := tengen.GetGame(gameID)
b, meta, err := goban.DecodeSGF(tengen.GetGameSGF(gameID))
```

---

## Gas Measurements

Measured with `gno test -v` and live `gnodev` transaction simulation:

| Operation | Board Size | Measured Gas | Share of 3B Block/Query Limit |
|---|---|---|---|
| `goban.NewBoard(19)` + `Play(15, 3)` | 19x19 | `586,347` | `0.02%` |
| Worst-case 324-stone single-move capture (`Play`) | 19x19 | `~33,805,082` | `1.13%` |
| `tengen.CreateChallenge` / `CreateCorrespondenceChallenge` | 9x9 / 19x19 | `~9.4M – 9.6M` | `~0.32%` |
| `tengen.PlayMove` | 9x9 / 19x19 | `~11.4M – 11.7M` | `~0.39%` |
| `tengen.ConfirmDeadStones` (scoring + Elo) | 9x9 | `16,969,602` | `0.57%` |
| `tengen.ConfirmDeadStones` (scoring + Elo) | 19x19 | `47,635,752` | `1.59%` |
| `cup.CreateCup` | — | `8,264,311` | `0.28%` |
| `tengen.PlayMove`, Onyx testnet, move 1 → move 21 of game #1 | 9x9 | `11.45M` → `17.52M` | `0.38%` → `0.58%` |
| `tengen.ConfirmDeadStones` (final, scoring + Elo), Onyx testnet game #1 | 9x9 | `15,549,691` | `0.52%` |

Gas for a move grows by roughly `0.3M` per stored move because the game record (moves and position history for superko) is loaded with the game; a 300-move 19x19 game stays near `100M` per move, about `3%` of the limit.

---

## Honest Limits

- **Scoring rules:** Chinese area scoring only (with tenths-integer komi, e.g. `75` = `7.5`). Territory (Japanese) rules are not implemented.
- **19x19 input ergonomics in gnoweb:** Because 361 clickable Markdown links per turn bloat Markdown size, 9x9 offers a one-click grid in `gnoweb` while 13x13 and 19x19 use the `PlayMove` form inside `gnoweb` — or click directly on any board size (`9x9`, `13x13`, `19x19`) in [`web/index.html`](web/index.html).
- **On-chain storage deposit:** Creating a match allocates board and history state on-chain (`~10.2–10.4 KB` / `~1.02–1.04 GNOT` storage deposit in local simulation).
- **Daily tsumego depth:** `r/tengen/daily` checks the critical single-move solution from a curated set of 14 classic shapes rather than multi-branch interactive opponent trees.
- **Daily answers are public:** realm source code is public on-chain, so the curated solutions can be read by anyone; the daily streak is a friendly honor system, not a contest.
- **Final tournament tiebreak:** standings order by points, then SOS, then wins; if all three are equal, the lower address string ranks first (the 3-player testnet cup ended in a three-way tie decided this way).
- **Demo players:** the testnet games were played between our own three test accounts to exercise every path on-chain; they are not ratings of real players.

---

## Credits

- **Gno Standard Library & Official Examples (`gnolang/gno`):** `p/nt/avl/v0`, `p/nt/seqid/v0`, `p/nt/mux/v0`, `p/nt/svg/v0`, `p/nt/ufmt/v0`, `p/nt/uassert/v0`, `p/nt/testutils/v0`, `p/nt/markdown/sanitize/v0`, `p/moul/txlink/v0`, `p/moul/md/v0`, and `p/jeronimoalbi/mdform/v0`.
- **Classic Public-Domain Go Archives & Tsumego:** 110 public-domain 19th-century Shusaku master game SGFs from [Andries Brouwer's CWI archive](https://homepages.cwi.nl/~aeb/go/games/) (`shusaku.tgz`, games `001`–`111` excluding blank record `030`), the 1846 Ear-Reddening Game, and classic public-domain life-and-death shapes.

## License

[MIT](LICENSE)
