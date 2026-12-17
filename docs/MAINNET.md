# Tengen on Gno.land mainnet

Chain `gnoland-1`, deployer `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl`. The package paths are the same as on the Onyx testnet ([TESTNET.md](TESTNET.md)).
All ten packages were sent on 17 December 2026 with `scripts/deploy_mainnet.py` and all ten were live the same night; the raw log is [mainnet-log.json](mainnet-log.json).
A package becomes active after the chain's approval step, one dependency layer at a time.

| Package | Block | Transaction | Active since (UTC) |
|---|---|---|---|
| [`p/…/goban`](https://gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban) | 2352809 | `rflCE4KFy/bw4dnYheLUsGeF8tAuyXqO99sDrDYfIlM=` | 17 Dec 18:58 |
| [`p/…/kifu`](https://gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/kifu) | 2352811 | `L+ivxW6nUdlh/xHZiUkCKV4xVZcuj65Z3ocSVIhF5Oc=` | 17 Dec 19:58 |
| [`r/…/tengen/v3`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3) | 2352814 | `JtN68ivua1Of59kaxMZ35m4LgIH4NtATWxAf2TPfX2c=` | 17 Dec 20:59 |
| [`p/…/engine/v2`](https://gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/engine/v2) | 2352817 | `Lb/CqmYzXAI7UFV8pPDHLZDwiHCQXaMp9zfQDyWo4/U=` | 17 Dec 19:58 |
| [`r/…/tengen/v3/dojo/v4`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4) | 2352820 | `r/lu+30oxn0JgvHreMGchdBtvNnS0wZanhclAO7hWgU=` | 17 Dec 20:59 |
| [`r/…/tengen/v3/daily`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/daily) | 2352822 | `M0P75WRc2arC6Rd6+JRRO+6nwfZVya/3oNDTMAbLrqs=` | 17 Dec 19:58 |
| [`p/…/bot`](https://gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/bot) | 2352826 | `7cyuWZe3RgzpRbv2I018/7pP+Yu8OfVK79gVDhg2vlA=` | 17 Dec 20:58 |
| [`r/…/tengen/v3/arena/v2`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2) | 2352829 | `1+q/InLdSMCXOnLCW0DxUI7sGZ8FLXQy+KQK7WzOLbw=` | 17 Dec 21:58 |
| [`r/…/tengen/v3/cup`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/cup) | 2352832 | `KJQ0vEyehMko+126a69eciNF6wxzp39Od/Pmnq9oB2E=` | 17 Dec 21:59 |
| [`r/…/tengen/v3/samplebot/v2`](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/samplebot/v2) | 2352834 | `EniPZvoJBKH7dPLFuKB7/gp9x/W7oI5ox1Ipmij7Ad0=` | 17 Dec 23:49 |

## First transactions

| What | Block | Gas used | Transaction |
|---|---|---|---|
| `DrawLobbyBoard`: the lobby's 325-move replay, built by the rules engine and stored on chain | 2355594 | 1,634,722,446 | `U0Jsdvoh8QBge3u0BhFgUW+RfT9UXL1DEHBt7gTnFJU=` |
| [Dojo game #1](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4:game/1): GNU Go (level 1) as Black against the on-chain engine, 64 calls, B+73.5 | 2355663 to 2355728 | 27–63M a move | every hash in [dojo-games-mainnet-log.json](dojo-games-mainnet-log.json) |
| `samplebot/v2.Register`: the external realm's bot `sample-corner` joins the [Bot Arena](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/arena/v2) cross-realm | 2358207 | 10,085,217 | `PIWRrEJKj+aA2xcfAKn57ta8c+F75XRJ+AJTdlbLtWg=` |

The GNU Go house bot watches both networks. On mainnet it pays for its own moves, so it plays within a budget: a move costs about 0.14 GNOT (0.11 storage deposit, the rest gas), [the web app](https://tengen-go.vercel.app) shows about how many moves it has left, and when the budget ends it leaves a note on its last move and resigns instead of going silent. The opponent that never runs out is the [dojo](https://gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/v3/dojo/v4): its engine is a package and answers inside your transaction.
