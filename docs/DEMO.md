# Tengen — 90–120s Demo Script

**Target runtime:** ~105 seconds · **Format:** Screen recording of `gnoweb` + `web/index.html` + Sabaki + terminal

---

## 0:00 – 0:10 · Hook
- **Visual:** Tengen Lobby open in `gnoweb`.
- **Voiceover:** *"Go, in Go, on Gno. Tengen is a correspondence Go server that can never go offline — every move is a transaction, day clocks and captures run deterministically on-chain, and the board renders itself inside gnoweb."*

## 0:10 – 0:25 · Correspondence Challenge & Shareable Invite
- **Visual:** Submit **CreateCorrespondenceChallenge** (9x9, 7.5 komi, 3 days/move), copy `:challenge/<addr>` invite path, switch to second account, and click **Accept**.
- **Voiceover:** *"Anyone can open a 9x9, 13x13, or 19x19 match with multi-day correspondence clocks or fast block timers, or share a permanent Challenge Me link straight to their Gno address."*

## 0:25 – 0:50 · Moves, Capture, Ko & Position Card
- **Visual:** Open `:game/<id>`. Show the kaya-wood SVG board and one-click 9x9 grid (or click an intersection in `web/index.html`). Play a corner capture (`B1`, `A1`, `A2`) showing captures increment to `1`, attempt an illegal suicide move to show `goban` aborting cleanly, and open `:svg/<id>` to show the shareable position card.
- **Voiceover:** *"Every move re-renders the SVG on-chain and updates shareable position cards. Captures, suicide prohibition, simple ko, and positional superko are enforced by our `goban` package — verified against 110 classic Shusaku master games in tests."*

## 0:50 – 1:10 · Scoring, SGF Export & Sabaki
- **Visual:** Click **Pass Turn** for both players to enter `StatusScoring`. Show live **Projected Chinese Score**, **Dispute & Resume**, and **Confirm Dead Stones** (`W+4.5`). Open `:sgf/<id>` and load the exported SGF FF[4] in Sabaki.
- **Voiceover:** *"Two passes enter dead-stone agreement with on-chain Chinese area scoring and full SGF FF[4] export ready for Sabaki or OGS."*

## 1:10 – 1:35 · Daily Tsumego & On-Chain Cup Tournaments
- **Visual:** Open **Daily Tsumego** (`.../tengen/daily`), solve today's puzzle, then open **Tournaments** (`.../tengen/cup`) showing Round-Robin / Swiss pairings, live standings, and SOS tiebreaks linked directly to Tengen games.
- **Voiceover:** *"`goban` and `tengen` are composable building blocks: Daily Tsumego verifies life-and-death problems and streaks, while Tengen Cup runs free-entry Round-Robin and Swiss tournaments completely on-chain."*

## 1:35 – 1:50 · Closing & Guarantees
- **Visual:** Terminal showing `gno test ./...` passing (`p/goban`, `r/tengen`, `r/daily`, `r/cup`) and optional bot `scripts/bot` making a move.
- **Voiceover:** *"No wagering, no admin overrides, permissionless timeout claims, and 100% open Gno source. Tengen — Go that outlives any server."*
