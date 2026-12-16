# Testnet Deployment & On-Chain Games

## Network

- **Chain:** Onyx testnet `onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443`
- **Web UI (gnoweb):** https://onyx.testnets.gno.land
- **Explorer:** [gnoscan](https://gnoscan.io/?chainId=onyx-1)

### Public RPC stalls, measured (8-9 Dec 2026)

The house bot runs around the clock against the public RPC, and six times in two days it timed out for 4 to 13 minutes. To tell our bug from the network's, we put the bot's packet log (connection headers only) next to the chain's own block data. In every window the blocks kept coming at about 16 a minute, while transactions from everyone fell to 0-1 a minute:

| Window (UTC) | Blocks / min | Txs / min before | during | after |
|---|---|---|---|---|
| 8 Dec 09:57-10:09 | 13-18 | 2-13 | 0 (one at 10:05) | 3-7 |
| 8 Dec 15:56-15:59 | 15-17 | 2-11 | 0 | 4-14 |
| 8 Dec 16:53-16:57 | 14-18 | 2-16 | 0 (one at 16:55) | 9-19 |
| 9 Dec 03:21-03:24 | 15-18 | 1-16 | 0 | 4-12 |
| 9 Dec 17:16-17:20 | 14-16 | 16-25 | 0-2 | 8-17 |
| 9 Dec 17:24-17:30 | 14-17 | 8-17 | 0-1 | 3-15 |
| 10 Dec 08:24-08:38 | 15.8 | 8.7 | 0.1 | 6.7 |
| 10 Dec 17:20-17:25 | 17.1 | 6.9 | 2.2 | 10.5 |
| 10 Dec 18:23-18:28 | 17.2 | 9.2 | 0.9 | 6.4 |
| 10 Dec 18:35-19:00 | 17.1 | 6.5 | 0.4 | 8.7 |
| 10 Dec 19:08-19:36 | 17.1 | 8.8 | 0.3 | 3.5 |

On 10 Dec (rates averaged over each window and the 10 minutes on each side) the windows grew to 25-28 minutes, and from about 19:40 UTC the load balancer itself answered `502` or nothing: at 20:04-20:06 UTC `GET /status` failed the same way from two networks while gnoweb answered. Added to the issue: [gnolang/gno#6604 (comment)](https://github.com/gnolang/gno/issues/6604#issuecomment-7598899853).

During a window the connection and TLS handshake complete, the first one to three requests of a polling round are answered as usual, and then one request gets no answer at all. It looked the same before and after the RPC moved from a Cloudflare front to an AWS load balancer (9 Dec, about 04:00 UTC), and it was seen from a second network too. None of the windows began right after one of our transactions. Reported with the data: [gnolang/gno#6604](https://github.com/gnolang/gno/issues/6604).

On 11 Dec Cumulo added the official RPC to its EndPoint Scan (checked every 5 minutes from four regions) and pointed to its list of healthy Onyx RPCs from other operators ([comment on #6604](https://github.com/gnolang/gno/issues/6604#issuecomment-7612296534)). Its incident log recorded the official RPC down 06:57-07:22 UTC that day. At 08:13 UTC the house bot's reads were still timing out on the official RPC while `rpc.onyx-1.gno.aviaone.com` answered the same `GameCount()` in 0.42 s, so the house bot now takes a list of RPCs (`TENGEN_RPC_FALLBACKS`) and moves to the next one after a timeout, a dropped connection or a load balancer page. Transactions are signed on the bot's machine and the RPC only relays them; the account sequence number keeps a move from landing twice. Deployed at 08:15 UTC: the first tick failed on the official RPC and the bot recovered on AviaOne 21 s later.

With two RPCs the bot still had failed ticks. From 11 Dec 20:27 to 12 Dec 11:17 UTC it logged 15 failed reads: 7 were AviaOne answering `-32600` with `i/o timeout` once, 8 were the official RPC timing out. Each one failed its tick and sent the next tick to the other RPC; four times that was the official RPC during one of its outages or within 20 minutes of one, so a second tick failed as well (up to 62 s without a move). Cumulo's incident log has the official RPC down 16 times from 11 Dec 06:57 to 12 Dec 11:27 UTC, for 10 to 80 minutes each, and scores it 52 of 100; four other operators' Onyx RPCs score 89 to 100. All five serve `onyx-1` at the same height and return the same `GameCount()`. The bot now has all five, the official RPC last, and a read that fails moves to the next RPC within the same tick. A tick fails only when every RPC fails, which is an outage of the network's public entry points and is reported as one; each move to another RPC is still reported as a warning, grouped by the RPC that failed. These failures were single RPCs, not the network: in 26,020 blocks (11 Dec 10:15 to 12 Dec 12:06 UTC, 0.40 transactions per block) runs of 27 or more empty blocks occurred 155 times, the longest 162, and 11 of the bot's 14 failed reads fell outside any run of 20 or more. In the first 24 hours after that change (12 Dec 11:49 to 13 Dec 11:49 UTC) the bot had no failed tick and no restart: a read moved to another RPC three times (seven warnings, the same seven events in Sentry), each time within the same read. Those warnings showed two fallbacks answering every read with HTTP 403. ITRocket and Hazen refuse Python's default `Python-urllib/3.x` User-Agent, while curl's same request gets 200. Hazen accepts a client that names itself, so every read now sends `tengen-housebot/1.0`; ITRocket also refuses that, and it is off the list rather than worked around. The bot now uses AviaOne, Cumulo, Hazen and the official RPC, in that order.

What the bot does about it: one error report per outage and one when it recovers (not one per 40 s tick), and after a `request timeout` on a broadcast it reads the game back before trying again, because on 9 Dec 11:46 such a timeout came back for a move that had in fact been committed.

## v3 (current, deployed 6 Dec 2026)

v3 adds move notes (`PlayMoveWithNote`: the reason for a move, stored with it), player names (`SetName`), queries for agents (`GetLegalMoves`, `GetBoardText`, `GetMoveNotes`), the classic games library `p/kifu` with step-through pages, and a lobby whose first screen is the 1846 ear-reddening game playing itself.

| Package | Live page | Deploy block | Deploy transaction |
|---|---|---|---|
| `p/kifu` | [/p/…/kifu](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/kifu) | 1651509 | [D19659791FFC…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D19659791FFCA2FDA0621B907B8FA84DC4D77213F00109FDFC7887A627A3D251) |
| `r/tengen/v3` | [/r/…/tengen/v3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3) | 1651580 | [3263749646ED…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=3263749646ED40DDFDB800FCF7BC198AA0798D0DA5B24EED70F4D8DE3C0E916A) |
| `r/tengen/v3/daily` | [/r/…/tengen/v3/daily](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/daily) | 1651513 | [A1ED4B358074…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A1ED4B358074E1506CFD8E79FCBD3E1787FA3B41C162AC0A126B9D05395FC4FB) |
| `r/tengen/v3/cup` | [/r/…/tengen/v3/cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup) | 1651596 | [3CB1821D76E7…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=3CB1821D76E72F4F2CC0CBF1FF92E28731CD6255F673FB078AE303D80FDDEE0F) |
| `p/engine` | [/p/…/engine](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/engine) | 1733063 | [2488B3FE2992…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=2488B3FE2992CE3DB3551323BE382BF7FA77F33AA60835B6077193ED9B0E90E6) |
| `r/tengen/v3/dojo` | [/r/…/tengen/v3/dojo](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo) | 1733064 | [B22A5C6F03E4…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=B22A5C6F03E45570B8EB353C34F79D0E1BA60DC777CB0B1122424EAFD7C6CCB6) |
| `p/engine/v2` | [/p/…/engine/v2](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/engine/v2) | 1743288 | [176F7D65B2E2…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=176F7D65B2E2210A7D97129D7F043843DB6203CF3141972C7F24AAD00200B29F) |
| `r/tengen/v3/dojo/v2` | [/r/…/tengen/v3/dojo/v2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v2) | 1743391 | [4B9ADC04A379…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=4B9ADC04A3790570548B80FF6FD8A7219D3A0F36575B9A939D7225FC4E5A5A76) |
| `p/bot` | [/p/…/bot](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/bot) | 1874382 | [A6ED48DA5C56…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A6ED48DA5C56049B74F0A57B38F74B81D6F9797D818D22BCAAFBD76D4FD5F505) |
| `r/tengen/v3/arena` | [/r/…/tengen/v3/arena](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena) | 1874860 | [CD5E97079926…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=CD5E97079926473CC1F88A24BB41628588CBD9B3C80939376AC17692597A49B1) |
| `r/tengen/v3/samplebot` | [/r/…/tengen/v3/samplebot](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/samplebot) | 1874875 | [2CB3C8A6CB76…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=2CB3C8A6CB7635D771C6AF9040D6C6C3257FEA93C0BD8C1936E6094ADF2F5568) |
| `r/tengen/v3/dojo/v4` | [/r/…/tengen/v3/dojo/v4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4) | 1898731 | [56C182E24331…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=56C182E24331C31BB3CA3BD48AC1924F3D52EBA3B3ECB11AAB32DD800D65E9E0) |
| `r/tengen/v3/arena/v2` | [/r/…/tengen/v3/arena/v2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2) | 1891224 | [4B06F664DFA4…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=4B06F664DFA4B3BBC7BB9CAC00E8D728827299A0241DB0EEF771F8CF7DA82A5C) |
| `r/tengen/v3/samplebot/v2` | [/r/…/tengen/v3/samplebot/v2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/samplebot/v2) | 1891240 | [CFEC7B02CF79…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=CFEC7B02CF79A22E424CD5A6C53812BA7B176D95EE4ECDB5B193F5192DFFB633) |
| `p/goban` | unchanged from v1 (block 1595445) | | |

**Enabling on Onyx.** Onyx now parks every new package until an approver enables it. The first v3 upload (block 1651512) drew the lobby animation in `init`; measured on a local node, that `init` costs about 1.6 billion gas, and the package was not enabled. The second upload (block 1651580) moves the drawing into its own transaction and was enabled within a minute; the tournament realm, which imports v3, was uploaded again after it (block 1651596). The lobby board was then drawn on chain once: [`DrawLobbyBoard` @ 1651611](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D521F83313251053B5E32EE3DD4B9345F95D98935840C9D0662460CEABBB1EDD), 1,634,689,142 gas.

### Games on v3

Every transaction is listed with hash and height in [`testnet-v3-games-log.json`](testnet-v3-games-log.json) (move points written as SGF points, e.g. `ee` = E5 on 9x9) (replay: [`scripts/replay_v3.py`](../scripts/replay_v3.py)) and, for the AI match, [`aimatch-log.json`](aimatch-log.json).

| Game | Board | Scenario | Result | Final transaction |
|---|---|---|---|---|
| [#1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/1) | 9x9 | Full game, two passes; Black marks B5 dead (revision 2); White's confirm built on revision 1 is **refused on chain**; both confirm revision 2, area scoring | **W+6.5** | [ConfirmDeadStones @ 1651653](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=F8292EF57BB4E48EE31760AEED72B5CDD5AB6A55F9B959D79932ECD7F66D6515) |
| [#2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/2) | 9x9 | Corner capture, White resigns | **B+R** | [Resign @ 1651659](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=042D9EA8DD10E42F8CC512D305A93965757C4799EC3015E23B45C6983664A958) |
| [#3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/3) | 9x9 | 3-block clock; White never moves; Black claims the timeout: **not rated** | **B+Time** | [ClaimTimeout @ 1651669](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=9DEF159E79E72745416195568E1BD1D74364D38568715B13882908532B15AE30) |
| [#4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/4) | 9x9 | E5 marked dead, Black disputes, play resumes, both confirm the final revision | **W+7.5** | [ConfirmDeadStones @ 1651683](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=1EB0C824EF46B13E2FB50AE93CE510036D605CBEBD8E96D89B87A03B02B4AC16) |
| [#5](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/5) | 19x19 | Correspondence, 3 days per move: 55 moves, White resigns | **B+R** | [Resign @ 1651767](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=EB0DC21D616CD0F1597DA5D483DAC6C3B7BE4F609F708610C14994A5BAFDF379) |
| [#6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/6) | 9x9 | **AI match:** Gemini 3.1 Flash Lite (Black) vs DeepSeek V4 Flash (White), every move with its model's reason (`PlayMoveWithNote`) | **W+88.5** | [ConfirmDeadStones @ 1653351](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=5F0436AEB431B423009DFF7D4007B2B0354D21766474C7E1CC48EA185FF6417F) |
| [#7](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/7) | 9x9 | Onyx Opening Cup round 1 | **B+R** | [RecordMatchResult @ 1651780](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=66F893D9201B0B155B9BCF2B35049ACA0FD3766CBAB587067ACACE420170254C) |
| [#8](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/8) | 9x9 | Onyx Opening Cup round 2 | **W+7.5** | [RecordMatchResult @ 1651794](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=30AC66F016CF8D660ED6DBDF10ACF910C2C1D9DFDC6BA1E791D9E2A6B779D889) |
| [#9](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/9) | 9x9 | Onyx Opening Cup round 3 | **W+R** | [RecordMatchResult @ 1651805](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=4B55705684D61C63D7D4E2C49D4E2ED3AD08D4EDEC3FAA4BE99B2C9C89333A6C) |
| [#10](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/10) | 9x9 | Open correspondence challenge, colours by lot: the house bot (GNU Go) accepted it within seconds; the maintainer account then resigned so the board would not sit waiting | **W+R** | [Resign @ 1653370](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=189F3DB5A70708C05A7957427964B4471731B17FA18F81B5E0F317537065B453) |
| [#11](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/11) | 9x9 | **AI vs house bot:** Gemini 3.1 Flash Lite (Black, with a note on every move) challenges GNU Go, which accepts and answers by itself; 47 Black moves, all the model's own | **W+33.5** | [ConfirmDeadStones @ 1653659](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A8527E1D7041D4285639C6251C064CD556B041EA1F5AD46AED4F5F3CE5E26693) |
| [#12](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/12) | 9x9 | Second AI match, **stopped**: at move 21 Gemini offered occupied points three times and the script played a random move; the cause (older stones missing from its prompt) was measured, fixed, and White resigned the game | **B+R** | [Resign @ 1659098](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=7FF041831242CABE03C938250A4ABF6CE97118B697218A08E39BB340BD462153) |
| [#13](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/13) | 9x9 | **AI match, clean:** Gemini 3.1 Flash Lite (Black) vs DeepSeek V4 Flash (White), every move with its model's reason; 74 moves, **all the models' own**, two passes, both accounts confirm | **W+3.5** | [ConfirmDeadStones @ 1659670](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=F4625CDBA1C66B33E82A6C1CC87189868C968F835FBECC63EA0E4B10BEED8E58) |
| [#14](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/14) | 9x9 | House-bot check after the 6 Dec bot update: a test account opened a challenge, the bot accepted it about 10 seconds later (block 1670494) and answered the first move one block after it (1670541); the test account then resigned | **W+R** | [CreateChallenge](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=358E3D4B39A991EB866A5D3ED4A324911A02CBAE54E1961810A86BC6CB6554F4) |
| [#15](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/15) | 9x9 | Game against the house bot (GNU Go), opened from another address, 9 moves played (last move block 1673395) | **Active** | — |
| [#16](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/16) | 9x9 | Challenge withdrawn before any move (block 1699300) | **Cancelled** | — |
| [#17](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/17) | 9x9 | **AI Cup #2:** Gemini 3.1 Flash Lite (B) vs House bot GNU Go (W), 46 moves | **W+17.5** | [ConfirmDeadStones @ 1724203](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=2F2CB63F29DD57A338B9ACB286B959940940FCC2838E07E5075D484CFE53C909) |
| [#18](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/18) | 9x9 | **AI Cup #2:** GPT-OSS 120B (B) vs DeepSeek V4 Flash (W), 111 moves | **W+8.5** | [ConfirmDeadStones @ 1726030](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=886B569316F7F3EF7F41C1DBCC69F31AF3DF470973F5A2F403D80AE0348D29F5) |
| [#19](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/19) | 9x9 | **AI Cup #2:** GPT-OSS 120B (B) vs Gemini 3.1 Flash Lite (W), 57 moves | **W+3.5** | [ConfirmDeadStones @ 1726390](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=7B9FAEF05D1A3DD7E7D2DA084644C7E3E047DFF398369BC562F95FD4EA3CB633) |
| [#20](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/20) | 9x9 | **AI Cup #2:** House bot GNU Go (B) vs DeepSeek V4 Flash (W), 79 moves (1 script fallback move noted) | **B+22.5** | [ConfirmDeadStones @ 1733020](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=8D07E8D5EAD76B20B05D6BEA9C1E726686CCD4D208872B619142659922DA4DCB) |
| [#21](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/21) | 9x9 | **AI Cup #2:** Gemini 3.1 Flash Lite (B) vs DeepSeek V4 Flash (W), 56 moves | **W+35.5** | [ConfirmDeadStones @ 1734085](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=FC09970AC8430B82A6072CA919029ADE300E807EEA96A907AF3DF3C4C3017FBD) |
| [#22](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3:game/22) | 9x9 | **AI Cup #2:** House bot GNU Go (B) vs GPT-OSS 120B (W), 75 moves (1 script fallback move noted) | **B+33.5** | [ConfirmDeadStones @ 1734226](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=45DE7FE3055E5746FCEAE3DCA46B9B3A0D1FEBEF4CC6260D5152499326ECBCD3) |

*(Games #23 and #24 are 0-move cancelled challenges at blocks 1739909 and 1740465.)*

**The AI matches, honestly.** Game #6 (122 moves, W+88.5) was the first run: on 23 of White's 61 turns DeepSeek returned an empty answer three times and the script played a random legal move, saying so in the note. Measured cause: DeepSeek V4 Flash reasons for about 10k-18k tokens per move and the OpenRouter providers ignore a separate reasoning cap, so with an 8k ceiling the answer came back empty (3 of 4 test calls); with 32k, 3 of 3 answered. Game #12 then exposed a second cause: the prompt held only the last twelve moves, and Gemini offered the older, occupied points (same position: 0 of 5 legal; with every move in the prompt: 5 of 5). Both fixes are in `scripts/aimatch/aimatch.py`. Game #13 is the clean match: 74 moves and no fallback. On four turns the first answer was unusable (Gemini offered an occupied point, three times over two turns; DeepSeek came back empty twice) and the retry, which resends the legal list, produced a legal move each time. Scored **W+3.5**. Every move, reason and transaction is in [`aimatch-log.json`](aimatch-log.json).

**The race, on chain:** at block 1651651 White sent `ConfirmDeadStones(1, 1)` after Black had changed the selection to revision 2; the realm refused it with `tengen: the dead-stone selection changed (now revision 2); review it and confirm again` ([transaction](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=623EFB908E51722097432CC1DE79A5437E37D39EA8FE44F08D6F2D2307874AD6)).

**Cup:** [Onyx Opening Cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup:cup/1), 3-player round-robin, 9x9, komi 7.5, 1 day per move: created, joined, started, three games linked and recorded. Status **Completed**.

**AI Cup #2:** [Cup #2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup:cup/2), 4-player round-robin (House bot GNU Go 3-0, DeepSeek V4 Flash 2-1, Gemini 3.1 Flash Lite 1-2, GPT-OSS 120B 0-3) across games #17–#22. Status **Completed**.

**On-chain engine & dojo (`docs/dojo-log.json`):** Replaying the same 11 moves of game #1 on Onyx (`r/tengen/v3/dojo` using `p/engine` vs `r/tengen/v3/dojo/v2` using `p/engine/v2`) produced identical engine answers while cutting per-move gas from 53.99M–65.09M gas down to 26.80M–31.74M gas (move 11 `H6 -> F5`: [dojo v1](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=3A9B6C2A969194CB5924B94DCECECA7609F5844796A6CA4B39C79C68867962F4) vs [dojo v2](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=365E7D0637BD5577DF7BDB612B65A3A6596CBF189B056B3D7C5725C9D52F7C82)).

**Copies, not pointers (16 Dec 2026).** `dojo/v4` and `arena/v2` return values and cloned boards, and a test plays on the returned board from another realm and checks that the match did not move (`TestAnotherRealmCannotChangeAMatch`). The same games were then played again: [dojo/v4 game #9](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/9) repeats the 11 moves above with the same engine answers for 27.8–32.7M gas a move, and the two arena matches gave the same results as before:
- [Match #1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2:match/1): `tactical` (B) vs `hunter` (W), 94 plies in 12 steps (95.3M–145.1M gas), **B+1.5** ([final tx @ 1891264](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=C6E23B320B90BFF116A326CDDD168A99119995F1DC38362C0C4EA65E07D38B23)).
- [Match #2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2:match/2): `sample-corner` (B), registered by `r/tengen/v3/samplebot/v2` (the source here names one local variable `size` where the deployed file has `n`) at [block 1891251](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=F21A14D0E749647E3AB48259811BAF1993BB96FAB3014FDA78D110D3503E12B9), vs `tactical` (W), 82 plies in 14 steps (103.3M–218.3M gas), **W+20.5** ([final tx @ 1891286](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=889B633D1B1F92C3720675EBC906A8A5F42D92887F00AB4CA9C64213E5EF6920)).

**Eight whole games against the on-chain engine (`docs/dojo-games-log.json`, 16 Dec 2026).** `scripts/dojo_games.py` played the other side from our test accounts: GNU Go, or a player that picks a random legal move and keeps its own eyes. Every move is in the log with its transaction hash, height and gas; the log was compared ply by ply with the game pages on Onyx.

| Game | Player | Result, winner | Plies | Gas per move and answer, average / highest | Last move |
|---|---|---|---|---|---|
| [#1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/1) | GNU Go 3.8, level 1 (Black) | **B+73.5**, player | 127 | 40.2M / 63.1M | [1898831](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=145D42F35290F702610612F8B56504C8C8C32A8CDED453C8C42E2DE19C318526) |
| [#2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/2) | GNU Go 3.8, level 1 (White) | **W+88.5**, player | 126 | 40.5M / 61.8M | [1898915](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A90EA594A141E307428D3428DCFA015147A7306A78D6411D9A0680AC24E8799D) |
| [#3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/3) | random legal moves, seed 1 (Black) | **W+88.5**, engine | 122 | 42.4M / 61.5M | [1899138](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=7E3B2B624BB2A6D0965DBFE266D3081619CF3F77195D3ACA22CF19F6E9C4348B) |
| [#4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/4) | random legal moves, seed 11 (White) | **B+5.5**, engine | 83 | 36.9M / 47.3M | [1899119](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=5AB302C0C16EE4D35044DB5DEAD7427A70AE100947EC72D0DC5B2D09CA0EBB9F) |
| [#5](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/5) | random legal moves, seed 2 (Black) | **W+64.5**, engine | 120 | 41.4M / 57.8M | [1898977](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=B53562B573280228BA5252443E3E709A0CE093567E4D1308E9A6428CEE76029E) |
| [#6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/6) | random legal moves, seed 12 (White) | **B+43.5**, engine | 95 | 37.4M / 50.5M | [1899098](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=50327FCEFBB4C7C9D86631FCC29B8F01CC5ACCCA507865F8CE6484B1393F4C11) |
| [#7](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/7) | random legal moves, seed 13 (White) | **B+19.5**, engine | 84 | 36.3M / 47.8M | [1899148](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=57359A66E1813DF5BCFFAD37491ED86D6DF72E1DCF786775521127C1AA0A7A0A) |
| [#8](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/8) | GNU Go 3.8, level 5 (White) | **W+32.5**, player | 92 | 35.5M / 43.7M | [1899197](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=C37B801D92697A486DB6C5BF74E525455369FD1EF68FFA07CDA06F1A7F2F2456) |

**First Bot Arena (`docs/arena-log.json`, 15 Dec 2026):** `p/bot`, `r/tengen/v3/arena` and the external bot realm `r/tengen/v3/samplebot` are live on Onyx. Three uploads of the arena whose code wrapped a bot's move in `recover()` (blocks 1874394, 1874521, 1874609) stayed parked; the next upload, with the `recover()` removed so that a panicking bot aborts the transaction, was enabled within a minute (block 1874860). `samplebot.Register()` registered `sample-corner` cross-realm at block 1874888 ([9.86M gas](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=C07C8614043289648B9BB822E5798B2AED5EADE6D27E6A617052FE350FA9D572)), followed by two full 9×9 matches stepped on chain:
- [Match #1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena:match/1): `tactical` (B) vs `hunter` (W) — 94 plies across 12 `StepMatch(1, 8)` calls (95.0M–144.8M gas per 8 plies), scored **B+1.5** ([final tx @ 1874901](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=90329764389CA63C528BC8F5B4521C1BDDCD2295377A7DBCCA3EE9F9830358BC)).
- [Match #2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena:match/2): external realm `sample-corner` (B) vs `tactical` (W) — 82 plies across 14 `StepMatch` calls (102.9M–217.9M gas; 7×8 plies + 7×4 plies as `sample-corner` clones the board per candidate point), scored **W+20.5** ([final tx @ 1874929](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D99334F8AE50E2158E4274EF2202CEB84C215B42DE44B5DD786A025DDD82234F)).

**Replay note:** game #5 stopped once at move 50 when the second test account ran out of testnet GNOT (the failed attempt is in the log); after a transfer from the deployer the replay continued from the moves already on chain.

## v2 (previous version, 5 Dec 2026)

v2 closes a race in dead-stone agreement: `ConfirmDeadStones(gameID, revision)` names the selection it agrees to, and any toggle, dispute or new scoring phase moves the revision, so a confirm sent before the other player's change is refused instead of agreeing to a selection the player never saw. v2 also caps a game at `size*size*3` plies (then scoring starts) and leaves a timeout before both players have moved unrated.

| Package | Live page | Deploy block |
|---|---|---|
| `r/tengen/v2` | [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2) | 1639396 |
| `r/tengen/v2/daily` | [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2/daily](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2/daily) | 1639398 |
| `r/tengen/v2/cup` | [https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2/cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2/cup) | 1639399 |
| `p/goban` | unchanged from v1 (block 1595445) | — |

### Games replayed on v2

All 145 successful and 1 deliberately refused transactions are listed with hash and height in [`testnet-v2-log.json`](testnet-v2-log.json); the replay is [`scripts/replay_v2.py`](../scripts/replay_v2.py).

| Game | Board | Scenario | Result | Transactions | Final transaction |
|---|---|---|---|---|---|
| [#1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/1) | 9x9 | Full game (same moves as v1 #1), two passes; Black marks B5 dead (revision 2); White's confirm built on revision 1 is **refused on chain**; both confirm revision 2, area scoring | **W+6.5** | 28 | [ConfirmDeadStones @ 1639500](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D17B53E1CC7F4FEA72B565832F91EEC00F60B30820017D399CC9DEBD71DBBDD3) |
| [#2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/2) | 9x9 | Corner capture, White resigns | **B+R** | 6 | [Resign @ 1639526](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=018D81047F35DAE41F2B0651529A7E584C75594301C553EEB0D5C8ECA2AA1077) |
| [#3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/3) | 9x9 | 3-block clock; White never moves; Black claims the timeout: **not rated**, both ratings unchanged | **B+Time** | 4 | [ClaimTimeout @ 1639536](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=37A46021A925E19BCA01E127B710D949ED471D8D64481A8A4DF1946E79EE5DF2) |
| [#4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/4) | 9x9 | E5 marked dead, Black disputes, play resumes, both confirm the final revision | **W+7.5** | 14 | [ConfirmDeadStones @ 1639587](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=D7BBB4C9C90CF3831C4001B82C33995407B3D51ABF898F29E977D16E72E573C6) |
| [#5](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/5) | 19x19 | Correspondence, 3 days per move: the 55 moves of v1 #5 replayed, White resigns | **B+R** | 58 | [Resign @ 1639645](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=388D7D472F3AAF04C0C5BB2E0EE3EDEFCE63B59FD89D8E604A649D8FB61D004B) |
| [#6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/6) | 9x9 | Onyx Opening Cup round 1 (linked, played and recorded on chain) | **B+R** | 8 | [RecordMatchResult @ 1639717](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=CB97584834A71BB0304DD834B3CC0049C0B7DEE120F29561B52B5566FBBB9656) |
| [#7](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/7) | 9x9 | Onyx Opening Cup round 2 (linked, played and recorded on chain) | **W+7.5** | 14 | [RecordMatchResult @ 1639731](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=959E8EB166C9931825218857A04CD01092A1CBFC3AC7139ACBE746BF0292BC2E) |
| [#8](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/8) | 9x9 | Onyx Opening Cup round 3 (linked, played and recorded on chain) | **W+R** | 9 | [RecordMatchResult @ 1639740](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=BE4E23B90968132F881F89D00EA8C925DF613FCAA934ECACE5C0D5FF9B20CD1A) |
| [#9](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2:game/9) | 9x9 | Open 9x9 correspondence challenge, colors by lot: the house bot accepted it 8 s after it started (block 1639839) and answers every move with GNU Go | **In play** | 1 | [CreateCorrespondenceChallenge @ 1639741](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=14F4894DCCCC1B4C70C2B43BB3E7D0BBDD7A9CA01801658C765D55EE3CF2E6B1) |

**The race, on chain:** at block 1639498 White sent `ConfirmDeadStones(1, 1)` after Black had changed the selection to revision 2; the realm refused it with `tengen: the dead-stone selection changed (now revision 2); review it and confirm again` ([transaction](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=51A2C3299435071F3D1EABABC9BC32A078E7D512E970E8E3B4885BA128403EC2)). White then confirmed revision 2.

**Cup:** [Onyx Opening Cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v2/cup:cup/1), 3-player round-robin, 9x9, komi 7.5, 1 day per move: created, joined, started, three games linked and recorded. Status **Completed**.

## v1 (previous version, 3 Dec 2026)

The v1 packages and their nine games stay on chain at `r/tengen`, `r/tengen/daily` and `r/tengen/cup`.

### v1 packages

| Package | Live page | Deploy block | Deploy tx |
|---|---|---|---|
| `p/goban` | [/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban) | 1595445 | [AD11957BBCBD…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=AD11957BBCBD681D1432F9F4E9F07A31EFAD42230E6912125E3A56EAF23A2E8C) |
| `r/tengen` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen) | 1595450 | [67D9720223AB…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=67D9720223ABEEDAAE86623930BC18A8F63F623FBBBFA433E92AB835BF8F038F) |
| `r/tengen/daily` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily) | 1595454 | [647BA7130A96…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=647BA7130A964DDEAE1C03108CEC5AB8C49DC5C3E9273474561BAAADC485400C) |
| `r/tengen/cup` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup) | 1595455 | [F36FB3E797C9…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=F36FB3E797C9927D2DDD9A612778C7711BCC3647C6227AF9E1D0290170138670) |

Each package was simulated first (`gnokey maketx addpkg -simulate only`) and then broadcast; `p/goban` used `290M` gas including its test files (the 110 classic games).

### v1 games

All moves are real `onyx-1` transactions between three test accounts: deployer `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl`, player 2 `g138lcdzqvfz8t3tnp8qh953qqtv5p3v7n5aemql`, player 3 `g1st3jmvqadpnfw9k5q7gf7ggju758f0gulgj9h9`.

| Game | Board | Scenario | Result | Transactions | Final transaction |
|---|---|---|---|---|---|
| [#1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/1) | 9x9 | Full game: two walls, White invades at B5, two passes, B5 marked dead, both confirm, area scoring | **W+6.5** | 27 | [ConfirmDeadStones @ 1595506](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=5E8DABE82ACDF7909E96FED2288F2835D70BC5E29A96297334FD6C84C0303F16) |
| [#2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/2) | 9x9 | Corner capture (B1, A1, A2 takes A1), then White resigns | **B+R** | 6 | [Resign @ 1595517](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=589A96BB93672B689EC648570EF9A86B77AD786022B61006D8B134F9E01BD632) |
| [#3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/3) | 9x9 | Block clock of 3 blocks: White never answers, Black claims the timeout | **B+Time** | 4 | [ClaimTimeout @ 1595535](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=21C8EB2996CADC3904952CE47238C005CDC4AEC564FD795B543F0A00ED73AD26) |
| [#4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/4) | 9x9 | Dead-stone dispute: Black's E5 marked dead, Black disputes, play resumes, both confirm | **W+7.5** | 14 | [ConfirmDeadStones @ 1595534](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=8976D5DE2A35C2C6878334FD2976CB5891F639F1B3763EFE3E5E59F3698DCF6D) |
| [#5](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/5) | 19x19 | 19x19 correspondence, 3 days per move: 55 moves played between 3 and 4 Dec, then White resigned | **B+R** | 58 | [Resign @ 1629852](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=DB7A630190D4C90CF2EE91D7AF5040467A5CACAC27BC5100087657ED74E080C3) |
| [#6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/6) | 9x9 | Cup round 1: player 2 vs player 3, White resigns | **B+R** | 6 | [Resign @ 1595599](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=B389105F787784A3477D41669D8B9CDB4D9C78C0C75DA7BC20C8E41E1D576C9A) |
| [#7](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/7) | 9x9 | Cup round 2: player 2 vs deployer, Black resigns | **W+R** | 7 | [Resign @ 1595609](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=1DE12ABADC4969DFA4A259AE19D3FB75A4907D6E976992A785799450E6E6A5FA) |
| [#8](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/8) | 9x9 | Cup round 3: deployer vs player 3, two passes, scored on-chain | **W+7.5** | 12 | [ConfirmDeadStones @ 1595626](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=BDBA548F6CD005AC93104DF439465719EAE5123871D20E983CA4114215457498) |
| [#9](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/9) | 9x9 | Open 9x9 correspondence challenge (3 days per move, colors by lot): any account can accept it | **Open** | 1 | [CreateCorrespondenceChallenge @ 1595694](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A2953D5645ECFE9A9629A17B5D9E91EF747478878E3CCE0F437C16AB04C58BB7) |

### v1 tournament

- [Onyx Opening Cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup:cup/1): 3-player round-robin, 9x9, komi 7.5, 1 day per move. 10 cup transactions (create, join, start, link three games, record three results). Status **Completed**.
- Each player beat one opponent and lost to the other, plus one bye: a three-way tie on points, SOS and wins, ranked by the final address-order tiebreak.
- Final transaction: [RecordMatchResult @ 1595627](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=2F9E644E390B2C6750AF7CC49509176096357F5383C49EE281FBCB6832C63CE8)

## Daily tsumego

- Deployer solved the day's puzzle with `B9`: [SolveDaily @ 1595553](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=DCACE905DC429C548788A0497B375B0B1016E17BD30CE3CB8A185AFF3D0B1FD2), returned `true`.

## Gas observed on testnet

- `PlayMove` in game #1 grew from `11,454,977` gas (move 1) to `16,362,613` gas (move 20) as the stored game record grows.
- Final `ConfirmDeadStones` with Chinese scoring and Elo update: `15,549,691` gas.
- Total: 100 transactions, each `0.1` GNOT fee at `1ugnot/1000gas`.

## Reproduce

```sh
gnokey maketx addpkg -pkgpath gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban -pkgdir ./p/goban \
  -gas-fee 400000ugnot -gas-wanted 320000000 -max-deposit 60000000ugnot \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 <key>
# then r/tengen, r/tengen/daily, r/tengen/cup with -pkgdir ./r/tengen, ./r/daily, ./r/cup

gnokey maketx call -pkgpath gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen -func PlayMove -args 5 -args Q16 \
  -gas-fee 100000ugnot -gas-wanted 80000000 -broadcast -chainid onyx-1 \
  -remote https://rpc.onyx.testnets.gno.land:443 <key>
```
