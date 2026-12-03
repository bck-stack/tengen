# Tengen — Go, in Go, on Gno

> *"Go, in Go, on Gno."* (Tengen = the center point of a Go board.)

**Tengen** brings the 4,000-year-old board game Go (Weiqi / Baduk) onto Gno.land. Every move is an on-chain transaction, the blockchain acts as the impartial referee, and the board renders itself directly inside `gnoweb` as a crisp SVG — no external backend server that can ever go offline.

---

## For the Judges

- **What it is:** A composable Go rules engine (`p/goban`), full match & Elo ladder realm (`r/tengen`), and daily life-and-death tsumego puzzle realm (`r/tengen/daily`), playable natively inside `gnoweb` with zero frontend server required.
- **Package & Realm Paths (`onyx-1` / `dev`):**
  - Pure Engine: `gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban`
  - Match Realm: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen`
  - Daily Tsumego: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily`
  - *(Note: Onyx testnet `onyx-1` deployment commands and local `gnodev` verification are in [`docs/TESTNET.md`](docs/TESTNET.md); live testnet deployment is awaiting human reCAPTCHA faucet funding at `https://faucet.gno.land`.)*
- **2-Minute Try Path (No Wallet Needed — Local `gnodev`):**
  ```sh
  gnodev local ./p/goban ./r/tengen ./r/daily
  ```
  Then open **http://127.0.0.1:8888/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen** in your browser.
- **2-Minute Try Path (With Adena Wallet or `gnokey`):**
  1. Open the realm URL in `gnoweb` (local or testnet).
  2. Submit the **CreateChallenge** form, click **Accept** on an open match, and play moves via the one-click 9x9 grid or `PlayMove` form — every action opens Adena or generates a `gnokey maketx call` command.
- **Expected `gno test` Output:**
  ```text
  $ gno test ./p/goban ./r/daily ./r/tengen
  ok      .\p\goban       2.26s
  ok      .\r\daily       2.27s
  ok      .\r\tengen      2.72s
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
2. **Finished games and ratings are immutable:** Nobody (including the deployer) can alter a completed game's result, move history, or a player's Elo rating — no admin override functions exist.
3. **Stalled games always end:** Any active or scoring-phase match whose opponent exceeds `timeoutBlocks` can be resolved by calling `ClaimTimeout`.
4. **Deterministic on-chain scoring:** After two consecutive passes, both players toggle dead groups and confirm; `goban.ScoreChinese` computes the final area score with komi directly from the agreed board state (or either player can click **Dispute & Resume** to continue play).
5. **Standard SGF export:** Every game can be exported in SGF FF[4] format (`:sgf/<id>` or `GetGameSGF`) and opened directly in Sabaki, Lizzie, or OGS.
6. **Honor & rating only:** There is no wagering, staking, or prize pooling of any kind.

---

## Architecture

```mermaid
flowchart TD
    goban["p/goban (Pure Stateless Go Engine)<br/>9x9 / 13x13 / 19x19 · Capture · Ko & Superko<br/>Chinese Scoring · SGF FF[4] · SVG Renderer"]
    tengen["r/tengen (Game & Ladder Realm)<br/>Challenges · Moves · Dead-Stone Agreement<br/>Block Timeouts · Elo Ladder · gnoweb UI"]
    daily["r/tengen/daily (Daily Tsumego Realm)<br/>Curated Public-Domain Puzzles<br/>On-Chain Verification · Solver Streaks"]
    ui["gnoweb / Adena / gnokey"]

    tengen -->|imports| goban
    daily -->|imports| goban
    ui -->|Render & MsgCall| tengen
    ui -->|Render & MsgCall| daily
```

### Importing `goban` from Other Realms

`p/goban` is pure and stateless. Any Gno realm can import it to verify moves, render SVG boards, score positions, or parse SGF records — as demonstrated by `r/tengen/daily`:

```go
import "gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban"

b, meta, err := goban.DecodeSGF("(;FF[4]GM[1]SZ[9];B[ee];W[cc])")
captured, err := b.PlayCoord("G7")
svgMarkdown := goban.RenderSVGMarkdown(b, "Position", goban.SVGOptions{ShowCoords: true})
```

---

## Gas Measurements

Measured with `gno test -v` and live `gnodev` transaction simulation:

| Operation | Board Size | Measured Gas | Share of 3B Block/Query Limit |
|---|---|---|---|
| `goban.NewBoard(19)` + `Play(15, 3)` | 19x19 | `586,347` | `0.02%` |
| Worst-case 324-stone single-move capture (`Play`) | 19x19 | `~33,805,082` | `1.13%` |
| `tengen.CreateChallenge` | 19x19 | `9,427,318` | `0.31%` |
| `tengen.PlayMove` | 19x19 | `11,388,369` | `0.38%` |
| `tengen.ConfirmDeadStones` (scoring + Elo) | 9x9 | `16,969,602` | `0.57%` |
| `tengen.ConfirmDeadStones` (scoring + Elo) | 19x19 | `47,635,752` | `1.59%` |

---

## Honest Limits

- **Scoring rules:** Chinese area scoring only (with tenths-integer komi, e.g. `75` = `7.5`). Territory (Japanese) rules are not implemented.
- **19x19 input ergonomics in gnoweb:** Because 361 clickable Markdown links per turn would bloat page size, 9x9 provides a one-click intersection grid while 13x13 and 19x19 use the `PlayMove` coordinate form (`Q16`, `D4`, `PASS`).
- **On-chain storage deposit:** Creating a match allocates board and history state on-chain (`~10.4 KB` / `1.04 GNOT` storage deposit for 19x19 in local simulation).
- **Daily tsumego depth:** `r/tengen/daily` checks the critical single-move solution from a curated set of 14 classic shapes rather than multi-branch interactive opponent trees.
- **Testnet funding:** `onyx-1` deployment requires human reCAPTCHA verification on `https://faucet.gno.land` before broadcasting `addpkg`; see [`docs/TESTNET.md`](docs/TESTNET.md).

---

## Credits

- **Gno Standard Library & Official Examples (`gnolang/gno`):** `p/nt/avl/v0`, `p/nt/seqid/v0`, `p/nt/mux/v0`, `p/nt/ufmt/v0`, `p/nt/uassert/v0`, `p/nt/testutils/v0`, `p/nt/markdown/sanitize/v0`, `p/moul/txlink/v0`, `p/moul/md/v0`, and `p/jeronimoalbi/mdform/v0`.
- **Go Game Records & Tsumego:** Classic public-domain Go shapes and the 1846 Ear-Reddening Game (*Inoue Gennan Inseki vs. Honinbo Shusaku*, public domain).
