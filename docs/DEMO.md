# Tengen — 90–120s Demo Script

**Target runtime:** ~105 seconds · **Format:** Screen recording of `gnoweb` + Sabaki + terminal

---

## 0:00 – 0:10 · Hook
- **Visual:** Tengen Lobby open in `gnoweb`.
- **Voiceover:** *"Go, in Go, on Gno. Tengen puts the 4,000-year-old game of Go completely on-chain — every move is a transaction, the chain is the referee, and the board renders itself inside gnoweb with zero backend servers."*

## 0:10 – 0:25 · Lobby & Challenge
- **Visual:** Scroll through **How to Play in 60 Seconds**, **Open Challenges**, and submit **CreateChallenge** (9x9, 7.5 komi). Switch to second account and click **Accept** on the open challenge.
- **Voiceover:** *"Anyone can open a 9x9, 13x13, or 19x19 challenge with custom komi and block timeout, or challenge a specific Gno address directly. Accepting takes one click."*

## 0:25 – 0:50 · Moves, Capture & Ko Enforcement
- **Visual:** Open `:game/<id>`. Show the kaya-wood SVG board, last-move ring, and one-click 9x9 coordinate grid. Play a corner capture (`B1`, `A1`, `A2`) showing captures increment to `1`. Then show a ko position (or attempt an illegal move such as suicide/ko via `gnokey` / form) and show the transaction rejected by `goban`.
- **Voiceover:** *"Moves update the on-chain board and re-render the SVG immediately. Captures, suicide prohibition, simple ko, and positional superko are all enforced deterministically by our pure `goban` package — illegal moves cannot be recorded."*

## 0:50 – 1:15 · Pass, Dead-Stone Agreement, Scoring & Sabaki SGF
- **Visual:** Click **Pass Turn** for both players to enter `StatusScoring`. Show the live **Projected Chinese Score** and **MarkDeadGroup** / **Dispute & Resume** / **Confirm Dead Stones** controls. Confirm from both players to finalize (`W+4.5`). Click **Download SGF** (`:sgf/<id>`), copy the SGF, and open it in Sabaki.
- **Voiceover:** *"Two passes enter dead-stone agreement. Both players confirm — or dispute to resume play — and the chain computes Chinese area scoring with komi. Every finished game exports cleanly to standard SGF FF[4] and opens straight in Sabaki."*

## 1:15 – 1:35 · Daily Tsumego & Elo Ladder
- **Visual:** Click **Daily Tsumego** in the top nav bar (`.../tengen/daily`). Show today's puzzle SVG, submit the solution coordinate (`SolveDaily`), and show the updated **Top Solver Streaks** table. Click **Ladder** back in Tengen to show the Elo standings (`1500` start, K=32).
- **Voiceover:** *"Tengen's pure `goban` package is composable — our separate Daily Tsumego realm imports it to verify life-and-death problems on-chain and track daily solver streaks, while the main realm updates an immutable Elo ladder."*

## 1:35 – 1:50 · Closing & Guarantees
- **Visual:** Terminal showing `gno test ./p/goban ./r/daily ./r/tengen` passing cleanly, then back to the Tengen Lobby.
- **Voiceover:** *"No wagering, no admin overrides, permissionless timeout claims so stalled games always finish, and 100% open Gno source. Tengen — a Go server that can never go offline."*
