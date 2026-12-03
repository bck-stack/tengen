# Tengen — A Correspondence Go Server That Can Never Go Offline

> *"Go, in Go, on Gno."* (Tengen = the center point of a Go board.)

Online Go servers go down, lose archives, and shut off ratings when hosting stops. **Tengen** puts the 4,000-year-old board game Go (Weiqi / Baduk) on Gno.land as permanent correspondence infrastructure: every move is an on-chain transaction, day-long correspondence clocks or fast block clocks run deterministically on-chain, the board renders itself directly inside `gnoweb` as SVG, and completed SGF game records live on-chain forever.

---

## For the Judges

- **What it is:**
  - `gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban` — Pure stateless Go rules engine (`9x9`, `13x13`, `19x19`), verified against **110 public-domain 19th-century Shusaku master games** replayed move-by-move in tests (`54/54` test suites in `p/goban`).
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen` — Correspondence Go (`1–30` days/move) and block-timed matches, dead-stone agreement, Elo ladder (`1500` start, `K=32`), shareable SVG position cards (`:svg/<id>`), and `"Challenge Me"` links (`:challenge/<addr>`).
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily` — Daily life-and-death tsumego realm importing `goban`, with UTC daily rotation and solver streaks.
  - `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup` — Free-entry Round-Robin and Swiss tournaments importing both `goban` and `r/tengen`, computing pairings, standings, and SOS tiebreaks on-chain.
  - **Optional clients:** Static single-file RPC + Adena web board ([web/index.html](web/index.html)) and CLI/RPC demo bot ([scripts/bot/main.go](scripts/bot/main.go), [docs/AI_AGENT.md](docs/AI_AGENT.md)).
  - *(Note: Onyx testnet `onyx-1` deployment commands and local `gnodev` verification are in [`docs/TESTNET.md`](docs/TESTNET.md); live testnet broadcast is awaiting human reCAPTCHA faucet funding at `https://faucet.gno.land`.)*

- **2-Minute Try Path (Local `gnodev` + `gnoweb`):**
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
  # ok .\p\goban  (54 tests including 110 replayed Shusaku games)
  # ok .\r\tengen (13 unit tests + 1 E2E filetest)
  # ok .\r\daily  (4 test suites across 14 curated puzzles)
  # ok .\r\cup    (4 tournament & bracket integration tests)
  ```

---

## Screenshots (`gnoweb`)

### Tengen Lobby & Elo Ladder
![Tengen Lobby](docs/screenshots/lobby.png)

### Active 9x9 Match with SVG Board & One-Click Controls
![Tengen Game Board](docs/screenshots/game-board.png)

### Daily Tsumego Challenge
![Daily Tsumego](docs/screenshots/daily-tsumego.png)

---

## Guarantees

The smart contracts enforce the following invariants by construction:

1. **Illegal moves cannot be recorded:** Out-of-bounds points, occupied intersections, suicidal plays, simple ko recaptures, positional superko board-state repetitions, and out-of-turn moves abort cleanly.
2. **Finished games, cups, and ratings are immutable:** Nobody (including the deployer) can alter a completed game's result, move history, tournament bracket, or a player's Elo rating — no admin override functions exist.
3. **Correspondence and fast clocks always settle:** Any active or scoring-phase match whose opponent exceeds `daysPerMove` (`CreateCorrespondenceChallenge`) or `timeoutBlocks` (`CreateChallenge`) can be resolved permissionlessly via `ClaimTimeout`.
4. **Deterministic on-chain scoring:** After two consecutive passes, both players mark dead groups and confirm; `goban.ScoreChinese` computes the final area score with komi directly from the agreed board state (or either player can click **Dispute & Resume** to continue play).
5. **Standard SGF export & shareable SVG cards:** Every match exports SGF FF[4] (`:sgf/<id>` / `GetGameSGF`) for Sabaki or OGS, plus a rich shareable position card (`:svg/<id>`) and player invite link (`:challenge/<addr>`).
6. **Honor & rating only:** Zero wagering, zero entry fees, and zero prize pooling.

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

---

## Honest Limits

- **Scoring rules:** Chinese area scoring only (with tenths-integer komi, e.g. `75` = `7.5`). Territory (Japanese) rules are not implemented.
- **19x19 input ergonomics in gnoweb:** Because 361 clickable Markdown links per turn bloat Markdown size, 9x9 offers a one-click grid in `gnoweb` while 13x13 and 19x19 use the `PlayMove` form inside `gnoweb` — or click directly on any board size (`9x9`, `13x13`, `19x19`) in [`web/index.html`](web/index.html).
- **On-chain storage deposit:** Creating a match allocates board and history state on-chain (`~10.2–10.4 KB` / `~1.02–1.04 GNOT` storage deposit in local simulation).
- **Daily tsumego depth:** `r/tengen/daily` checks the critical single-move solution from a curated set of 14 classic shapes rather than multi-branch interactive opponent trees.
- **Testnet funding:** `onyx-1` deployment requires human reCAPTCHA verification on `https://faucet.gno.land` before broadcasting `addpkg`; see [`docs/TESTNET.md`](docs/TESTNET.md).

---

## Credits

- **Gno Standard Library & Official Examples (`gnolang/gno`):** `p/nt/avl/v0`, `p/nt/seqid/v0`, `p/nt/mux/v0`, `p/nt/svg/v0`, `p/nt/ufmt/v0`, `p/nt/uassert/v0`, `p/nt/testutils/v0`, `p/nt/markdown/sanitize/v0`, `p/moul/txlink/v0`, `p/moul/md/v0`, and `p/jeronimoalbi/mdform/v0`.
- **Classic Public-Domain Go Archives & Tsumego:** 110 public-domain 19th-century Shusaku master game SGFs from [Andries Brouwer's CWI archive](https://homepages.cwi.nl/~aeb/go/games/) (`shusaku.tgz`, games `001`–`111` excluding blank record `030`), the 1846 Ear-Reddening Game, and classic public-domain life-and-death shapes.
