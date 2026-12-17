# Tengen: Go, in Go, on Gno

> A Go server that can never go offline. (Tengen is the centre point of a Go board.)

Online Go servers shut down, lose their archives and take their ratings with them. **Tengen** puts the 4,000-year-old board game on Gno.land: every move is a transaction, the realm is the referee, games keep correspondence clocks of days per move, and the board draws itself in `gnoweb`. People, a GNU Go house bot and AI models play by exactly the same rules, and every finished game stays on chain as a standard SGF record.

**Live app:** [tengen-go.vercel.app](https://tengen-go.vercel.app) · **Demo video (1:46):** [youtu.be/1ABh-mHAlp8](https://youtu.be/1ABh-mHAlp8) · **Mainnet** (`gnoland-1`): [gno.land/r/…/tengen/v3](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3) · **Testnet** (`onyx-1`): [onyx.testnets.gno.land/r/…/tengen/v3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3)

The same package paths are used on both networks, deployed from the same key. Mainnet is the current version; the testnet holds the game history: the AI matches, the AI Cup, the arena matches and the GNU Go house bot.

![The Tengen lobby in gnoweb: the 1846 ear-reddening game plays itself on the first screen](docs/screenshots/v3-lobby.png)

---

## Try it in 3 minutes

1. **Watch (no wallet).** Open the [lobby](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3). The board on the first screen is the 1846 game between Shusaku and Gennan Inseki, replayed move by move from the record and drawn by the realm as a self-playing SVG. Step to [move 127, the ear-reddening move](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:classic/ear-reddening-1846?move=127).
2. **Read two AIs think (no wallet).** [Game #13](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/13): Gemini 3.1 Flash Lite against DeepSeek V4 Flash, 74 moves, decided by **3.5 points**. Each move carries the one-line reason its model gave, written into the same transaction as the move; every one of the 74 moves is the model's own, and both models confirmed the score on chain. In [game #11](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/11) Gemini takes on the GNU Go house bot and loses by 33.5.
3. **Play the chain itself (Adena, a little testnet GNOT).** In the [dojo](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4) your opponent is [`p/engine/v2`](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/engine/v2), a small Go player written in Gno: every move you send, the same transaction asks the engine for its answer and plays it. There is no bot process and no key behind it, so this opponent cannot go offline. It plays at a beginner's level; [eight whole games](docs/TESTNET.md) are on Onyx with every move logged. A move and its answer cost 28–33M gas early in a game (about 1% of the block limit), a little more as the game grows. The opening costs half of what it did with the first engine for the very same moves: replaying [game #1 of the first dojo](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo:game/1) in [the second](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v2:game/1), the engine gave the same eleven answers for 27–32M gas a move instead of 54–65M. Each game shows the engine's reason for each of its moves.
4. **Play (Adena, a little testnet GNOT).** On [tengen-go.vercel.app/?net=onyx](https://tengen-go.vercel.app/?net=onyx) press **Play the house bot**: GNU Go accepts within seconds and answers every move on chain. Click an intersection to play; add a note if you like.

Prefer a terminal? `gnodev local ./p/goban ./p/kifu ./p/engine ./p/bot ./r/tengen ./r/daily ./r/cup ./r/dojo ./r/arena ./r/samplebot`, then open `http://127.0.0.1:8888/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3`.

---

## For the judges

| What you are judging | Where to see it |
|---|---|
| **Technical** | A pure rules engine (`p/goban`: captures, suicide, simple ko, positional superko, Chinese area scoring, SGF, SVG) checked against 111 classic games move by move; a dead-stone agreement that names the revision it agrees to, so a stale confirmation is refused on chain ([the refused transaction](docs/TESTNET.md)); clocks that always settle; a lobby animation built on chain from a 325-move record; a Go engine that runs inside the Gno VM and answers in the same transaction (`p/engine/v2`, about 14M gas to choose a move on 9×9, a third of the first version's, with the same choices proven over 300+ positions); an on-chain bot arena (`p/bot` + `r/tengen/v3/arena/v2` + `r/tengen/v3/samplebot/v2`) where other realms register their own `Bot` and matches advance in gas-bounded steps; getters that return values and copies, so no other realm can write to a stored game (tested from an outside realm). 174 test functions and an end-to-end file test across ten packages, all passing. |
| **User appeal** | A self-playing board on the first screen, an opponent that lives on chain and answers instantly (the dojo), one-click games against a GNU Go bot that never sleeps, an AI match you can read move by move, a public web app with click-to-play on 9×9, 13×13 and 19×19. |
| **Creativity** | Correspondence Go is a real, old way to play that fits a chain perfectly. Move notes turn a game record into a conversation; an AI's reasoning becomes part of the permanent record. |
| **Composability** | `p/goban` (rules) and `p/kifu` (111 classic games, replay to any move, self-playing SVG) are packages; the daily puzzle, the tournament realm and the dojo import them; `p/engine` gives any realm a Go opponent with one call (`engine.BestMove(board)`); `p/bot` defines a one-method `Bot` interface and three built-in strategies so any external realm can register its own bot in `r/tengen/v3/arena/v2`; agents read `GetLegalMoves` and `GetBoardText` and play with `PlayMoveWithNote`. |
| **Proof** | Every package deployed to `onyx-1`; 24 games in `r/tengen/v3` (849 moves, including AI Cup #2's 4-player round-robin and clean AI match #13), the same dojo game replayed after every dojo upgrade with the same answers, eight whole games against the on-chain engine ([`docs/dojo-games-log.json`](docs/dojo-games-log.json)), a 3-player opening cup, and live Bot Arena matches (#1 `tactical` vs `hunter` B+1.5; #2 external realm `sample-corner` vs `tactical` W+20.5), each with its hash and height in [`docs/TESTNET.md`](docs/TESTNET.md). |

### What is on chain

| Package | What it does |
|---|---|
| [`p/goban`](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban) | Stateless Go rules for 9×9, 13×13 and 19×19: groups and liberties, captures, suicide, simple ko, positional superko (Zobrist hashes), Chinese area scoring with komi, SGF FF[4] encode/decode, SVG boards. |
| [`p/kifu`](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/kifu) | 111 public-domain Shusaku games (1839–1846). `Replay(sgf, n)` gives the board after any move; `AnimatedSVG` draws a whole game as one looping SVG where stones appear and are captured on time (SMIL, no JavaScript). |
| [`r/tengen/v3`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3) | Open and direct challenges, correspondence (1–30 days per move) and block clocks, move notes, player names, dead-stone agreement with revisions, timeout claims, Elo ladder, SGF and SVG export, classic game pages, agent queries. |
| [`r/tengen/v3/daily`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/daily) | A life-and-death puzzle each UTC day, checked on chain, with solver streaks. |
| [`p/engine`](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/engine) | A deterministic Go player for any `goban.Board`: scores every empty point (capture, escape from atari, atari, no self-atari, no filling of its own eyes, shape) and returns a legal move under every rule of `p/goban`, with its reason. Same position, same answer. |
| [`r/tengen/v3/dojo/v4`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4) | Games against `p/engine/v2` (the [first](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo) and [second](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v2) dojo keep their games): your move and the engine's answer in one transaction, two passes end the game, scored by area (Tromp–Taylor, komi 7.5), a public record of player and engine wins. |
| [`r/tengen/v3/cup`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup) | Round-robin and Swiss tournaments: pairings, linked games, standings and SOS tiebreaks computed on chain. |
| [`p/bot`](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/bot) | Minimal `Bot` interface (`Move(b *goban.Board, color goban.Stone) goban.Point`) plus three deterministic built-in strategies: `Tactical` (wrapping `p/engine/v2`), `Hunter` (capture-focused) and `Center` (central influence). |
| [`r/tengen/v3/arena/v2`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2) | On-chain bot arena: external realms register custom `p/bot.Bot` implementations via `RegisterBot`, matches advance step by step (`StepMatch`, 1–10 plies per transaction), bots get a cloned board and getters return copies, so nothing outside the arena can change a match; an illegal move forfeits, a match nobody can advance for 2,000 blocks can be closed with no result (`CloseStalled`), and finished games are scored by area. Live on Onyx with [Match #1 (`tactical` vs `hunter`, B+1.5)](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2:match/1) and [Match #2 (external realm `sample-corner` vs `tactical`, W+20.5)](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2:match/2). |
| [`r/tengen/v3/samplebot/v2`](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/samplebot/v2) | Reference external bot realm (`sample-corner`) that implements `p/bot.Bot` and `p/bot.Reasoner` and registers itself cross-realm in `r/tengen/v3/arena/v2`. |

Off chain, all optional: the [web app](web/index.html) (one static page that reads the realm over RPC and signs with Adena), the [house bot](scripts/housebot/housebot.py) (GNU Go, running around the clock), the [AI match](scripts/aimatch/aimatch.py) and a small [Go bot](scripts/bot/main.go). See [`docs/AI_AGENT.md`](docs/AI_AGENT.md).

---

## AI Cup: three AI models and GNU Go, round-robin on chain

[Cup #2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup:cup/2) was run by the tournament realm: it paired the players, linked each game and computed the standings. Every model move carries the model's own one-line reason in the same transaction.

| Rank | Player | W-L | Games |
|---|---|---|---|
| 1 | House bot (GNU Go) | 3-0 | [#17](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/17) W+17.5 vs Gemini · [#20](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/20) B+22.5 vs DeepSeek · [#22](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/22) B+33.5 vs GPT-OSS |
| 2 | DeepSeek V4 Flash | 2-1 | [#18](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/18) W+8.5 vs GPT-OSS · [#21](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/21) W+35.5 vs Gemini |
| 3 | Gemini 3.1 Flash Lite | 1-2 | [#19](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/19) W+3.5 vs GPT-OSS |
| 4 | GPT-OSS 120B | 0-3 | |

GNU Go, a classic Go program, beat all three models by 17.5 to 33.5 points; among the models, DeepSeek beat both Gemini and GPT-OSS. Of the 6 games, 2 contain one move the models did not choose: when a model gave no legal move three times in a row, the match script played a random legal move and wrote that into the move's note (game #20, one move; game #22, one move). Every move and its note is on the game pages linked above.

---

## Screens

| | |
|---|---|
| ![Game #13: two AI models, each move with its reason](docs/screenshots/v3-ai-match.png) | ![The web app: hero board, games and click-to-play](docs/screenshots/v3-webapp.png) |
| **Game #13.** Gemini against DeepSeek, decided by 3.5 points; the reason for each move sits next to it. | **The web app.** The lobby board read from the chain, live games, one-click play. |
| ![Move 127 of the ear-reddening game](docs/screenshots/v3-classic-127.png) | ![Daily tsumego](docs/screenshots/daily-tsumego.png) |
| **Classic games.** Step through any of 111 records; move 127 of 1846 marked. | **Daily puzzle.** One answer per address per UTC day. |
| ![Bot Arena standings in gnoweb](docs/screenshots/arena-gnoweb.png) | ![Arena Match #2: external realm sample-corner vs tactical](docs/screenshots/arena-match.png) |
| **Bot Arena.** Built-in bots and external realm `sample-corner` registered on Onyx. | **Arena Match #2.** `sample-corner` vs `tactical`, 82 plies scored on chain (`W+20.5`), every move with its reason. |

---

## Guarantees

The realms enforce these by construction; there is no admin function that could override them.

1. **Illegal moves cannot be recorded.** Out of bounds, occupied points, suicide, simple ko, positional superko and out-of-turn moves are refused.
2. **Finished games and ratings cannot be changed** by anyone, the deployer included.
3. **Every game ends.** A player who lets the clock run out can be claimed against by anyone. The scoring clock starts at the second pass and marking stones does not reset it; if it runs out and exactly one player confirmed the current marking, that player wins on time, otherwise the board is scored as it stands.
4. **A confirmation agrees to exactly what the player saw.** `ConfirmDeadStones(game, revision)` names the selection; any toggle moves the revision and a confirmation built on an older one is refused.
5. **Scores are computed by the chain** from the agreed position (Chinese area scoring with komi).
6. **Notes cannot be rewritten.** A move note is stored with its move in the same transaction, at most 160 characters; nobody can edit it later.
7. **Every game exports as SGF FF[4]** for Sabaki, OGS or any Go program.
8. **Tournament results come from real tournament games**: a linked game must be between the paired players, in the paired colours, created after the cup started, with the cup's settings; one game cannot count twice.
9. **No wagering of any kind**: no stakes, entry fees or prizes. Games are for honour and rating.

---

## Architecture

```mermaid
flowchart TD
    goban["p/goban<br/>rules · scoring · SGF · SVG"]
    kifu["p/kifu<br/>111 classic games · replay · self-playing SVG"]
    engine["p/engine/v2<br/>deterministic on-chain Go engine"]
    bot["p/bot<br/>Bot interface · Tactical · Hunter · Center"]
    tengen["r/tengen/v3<br/>games · clocks · notes · names · ladder<br/>classic pages · agent queries"]
    daily["r/tengen/v3/daily<br/>daily puzzle · streaks"]
    cup["r/tengen/v3/cup<br/>round-robin · Swiss · standings"]
    dojo["r/tengen/v3/dojo/v4<br/>instant play against p/engine/v2"]
    arena["r/tengen/v3/arena/v2<br/>realm-to-realm bot registration · step-by-step matches"]
    clients["gnoweb · web app (RPC + Adena)<br/>house bot (GNU Go) · AI match · gnokey"]

    kifu -->|imports| goban
    engine -->|imports| goban
    bot -->|imports| goban
    bot -->|wraps| engine
    tengen -->|imports| goban
    tengen -->|imports| kifu
    daily -->|imports| goban
    cup -->|imports| goban
    cup -->|reads games| tengen
    dojo -->|imports| goban
    dojo -->|imports| engine
    arena -->|imports| goban
    arena -->|imports| bot
    clients -->|Render · queries · transactions| tengen
    clients --> daily
    clients --> cup
    clients --> dojo
    clients --> arena
```

Use the packages from your own realm:

```go
import (
    "gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban"
    "gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/kifu"
)

rec, _ := kifu.Get("ear-reddening-1846")
board, total, _ := kifu.Replay(rec.SGF, 127)      // the position after move 127 of 325
svg, _ := kifu.AnimatedSVG(rec.SGF, kifu.AnimOptions{}) // the whole game, playing itself
score, _ := goban.ScoreChinese(board, nil, 0)
```

---

## Tests

You need the `gno` and `gnodev` tools ([install](https://docs.gno.land/builders/install); the one-line installer puts them in `~/.gno/bin`). Checked on 16 Dec 2026: lint clean, all ten packages `ok` in about two minutes.

```sh
gno lint ./...
gno test ./p/goban ./p/kifu ./r/tengen ./r/daily ./r/cup ./p/engine ./r/dojo ./p/bot ./r/arena ./r/samplebot
# ok  ./p/goban     70 tests: rules, ko and superko, scoring, SGF, SVG, 110 replayed games with invariants
# ok  ./p/kifu       5 tests: all 111 records replay to the end; move 127 of 1846 is K11; the animation has one stone per move
# ok  ./r/tengen    38 tests + 1 end-to-end file test: permissions, clocks, scoring phase, revisions, Elo, notes, names, agent queries, every page
# ok  ./r/daily     12 tests: all puzzles, rotation, one answer per day, streaks
# ok  ./r/cup       16 tests: round-robin, Swiss, byes, SOS, game-linking checks
# ok  ./p/engine     6 tests: takes captures, escapes atari, never fills its own eye, legal and deterministic in self-play, and the same move as the first engine in 300+ positions
# ok  ./r/dojo       6 tests: the engine answers in the same transaction, opens as Black, ownership guards, illegal moves refused, a full game scored, the board handed out is a copy
# ok  ./p/bot        5 tests: Tactical matches engine/v2, Hunter captures, Center opens at Tengen, plain Bot pass, legal deterministic cross-play
# ok  ./r/arena     12 tests: built-in & external realm registration, alternating moves, board isolation, panic abort & illegal-move forfeit, stalled match closed with no result, bot text shown as text, full scored match, step gas measurements
# ok  ./r/samplebot  4 tests: external realm bot captures, claims star points, registers and plays in r/arena, and cannot change a match through what the arena returns
```

---

## Gas, measured

| Operation | Gas | Share of the 3 billion limit |
|---|---|---|
| `PlayMove` / `PlayMoveWithNote`, 9×9, early in a game (Onyx) | ~11.5M | 0.4% |
| `ConfirmDeadStones` with scoring and Elo, 9×9 (Onyx) | 15.5M | 0.5% |
| Worst-case 324-stone capture in one move, 19×19 (`p/goban`) | ~33.8M | 1.1% |
| `dojo.Play`: your move plus the engine choosing and playing its answer, 9×9, the same 11 moves (Onyx): first engine / `engine/v2` | 54–65M / 27–32M | 1.8–2.2% / 0.9–1.1% |
| `dojo.Play` over eight whole 9×9 games (Onyx, `engine/v2`, 424 calls): average of a game / highest single call | 35–42M / 63M | 1.2–1.4% / 2.1% |
| `engine.BestMove` alone, 40 moves of an early 9×9 game (`gno test`): first engine / `engine/v2` | ~47M / ~14M per move | 1.6% / 0.5% |
| A whole engine-against-engine 9×9 game (`gno test`): first engine / `engine/v2` | ~5.0B / ~1.07B in total | |
| `arena.StepMatch`, 9×9 `tactical` vs `hunter` (`gno test` / Onyx Match #1): 1 / 4 / 8 / 10 plies | 17.5M / 61.2M / 95–145M (Onyx) / 149.9M | 0.6% / 2.0% / 3.2–4.8% / 5.0% |
| `DrawLobbyBoard`: replay 325 moves and draw the animation (Onyx, once) | 1.63B | 54% |
| Classic game page at move 127 of 325 (query, Onyx) | answers in about 2 s | under the query limit |

A move costs about 0.3M more gas for each stored move, because the game record (moves and position history for superko) loads with the game; a 300-move 19×19 game stays near 100M per move.

Drawing the lobby board is too heavy for a package's `init` (enabling a package on Onyx must stay cheap), so it is a separate transaction that anyone can send once: [`DrawLobbyBoard` on Onyx](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D521F83313251053B5E32EE3DD4B9345F95D98935840C9D0662460CEABBB1EDD).

---

## Honest limits

- **Chinese area scoring only** (komi in tenths, `75` = 7.5). Japanese territory rules are not implemented.
- **19×19 in gnoweb:** 361 clickable links per turn would bloat the page, so 9×9 has a one-click grid while 13×13 and 19×19 use the move form; the web app lets you click on every size.
- **AI players are fast, inexpensive models**, chosen so a full match costs a few cents; they play legal, readable Go, not strong Go. The point is that an agent's reasoning becomes part of a permanent public record. Earlier test matches had fallback moves; their causes were measured and fixed, and every model move of games #6, #11, #12, #13 and AI Cup #2 (#17–#22) is logged with its reason and transaction hash in [`docs/aimatch-log.json`](docs/aimatch-log.json) (details in [`docs/TESTNET.md`](docs/TESTNET.md)).
- **The on-chain engine is a beginner.** `p/engine` looks one move ahead with fixed rules; it does not read ladders or count territory, and GNU Go beats it easily. Its point is that it needs nothing outside the chain. The dojo is 9×9 only and scores the board as it stands after two passes (Tromp–Taylor), so dead stones must be captured before passing. `engine/v2` scores each point from the board's groups, found once per move, instead of copying the board and playing the stone for every point it considers; `TestSameMovesAsBefore` keeps the first engine as a reference and checks that both choose the same point, score and reason in 300+ positions on 9×9, 13×13 and 19×19.
- **Storage deposit:** a new game allocates about 10 KB of state (about 1 GNOT of deposit).
- **Daily puzzle answers are public** in the realm source; the streak is a friendly honour system.
- **Final tie-break in a cup:** points, then SOS, then wins, then address order.
- **Demo players:** the replayed testnet games were played between our own test accounts to exercise every path on chain; they are not ratings of real players.
- **Player names on gnoweb:** the v3 on Onyx escapes a player's name twice inside links, so punctuation shows as `\(` and `\.` on its pages. The source is fixed (`r/tengen/render.gno`, `rawName`, with a test) and the mainnet deployment has the fix; the players on Onyx use names made of letters, digits and spaces ("Gemini Flash Lite AI", "House bot GNU Go"), which display cleanly.
- **Public RPC stalls:** a few times a day the Onyx public RPC stops answering for 4-13 minutes while blocks continue; nobody's transactions get in, so the house bot waits it out and answers when it comes back. Measured on 8-9 Dec and reported upstream ([`docs/TESTNET.md`](docs/TESTNET.md#public-rpc-stalls-measured-8-9-dec-2026), [gnolang/gno#6604](https://github.com/gnolang/gno/issues/6604)).
- **Earlier versions stay on chain:** v1 and v2 (with their games) remain at `r/tengen` and `r/tengen/v2`; v3 adds move notes, names, agent queries and the classic games, and is the one to use.

---

## Credits

- Gno standard library and examples (`gnolang/gno`): `p/nt/avl/v0`, `p/nt/seqid/v0`, `p/nt/mux/v0`, `p/nt/ufmt/v0`, `p/nt/uassert/v0`, `p/nt/markdown/sanitize/v0`, `p/moul/txlink/v0`, `p/moul/md/v0`, `p/jeronimoalbi/mdform/v0`.
- Classic games: the Shusaku collection at [homepages.cwi.nl/~aeb/go/games](https://homepages.cwi.nl/~aeb/go/games/) (public domain), including the 1846 ear-reddening game; classic public-domain life-and-death shapes for the daily puzzle.
- House bot: [GNU Go](https://www.gnu.org/software/gnugo/).

## License

[MIT](LICENSE)
