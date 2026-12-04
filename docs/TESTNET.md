# Testnet Deployment & On-Chain Games

## Network

- **Chain:** Onyx testnet `onyx-1` (`v1.0.0-rc.0`), RPC `https://rpc.onyx.testnets.gno.land:443`
- **Web UI (gnoweb):** https://onyx.testnets.gno.land
- **Explorer:** [gnoscan](https://gnoscan.io/?chainId=onyx-1)

## Packages (deployed 3 Dec 2026)

| Package | Live page | Deploy block | Deploy tx |
|---|---|---|---|
| `p/goban` | [/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban](https://onyx.testnets.gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban) | 1595445 | [AD11957BBCBD…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=AD11957BBCBD681D1432F9F4E9F07A31EFAD42230E6912125E3A56EAF23A2E8C) |
| `r/tengen` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen) | 1595450 | [67D9720223AB…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=67D9720223ABEEDAAE86623930BC18A8F63F623FBBBFA433E92AB835BF8F038F) |
| `r/tengen/daily` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily) | 1595454 | [647BA7130A96…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=647BA7130A964DDEAE1C03108CEC5AB8C49DC5C3E9273474561BAAADC485400C) |
| `r/tengen/cup` | [/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup) | 1595455 | [F36FB3E797C9…](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=F36FB3E797C9927D2DDD9A612778C7711BCC3647C6227AF9E1D0290170138670) |

Each package was simulated first (`gnokey maketx addpkg -simulate only`) and then broadcast; `p/goban` used `290M` gas including its test files (the 110 classic games).

## Games played on-chain

All moves are real `onyx-1` transactions between three test accounts: deployer `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl`, player 2 `g138lcdzqvfz8t3tnp8qh953qqtv5p3v7n5aemql`, player 3 `g1st3jmvqadpnfw9k5q7gf7ggju758f0gulgj9h9`.

| Game | Board | Scenario | Result | Transactions | Final transaction |
|---|---|---|---|---|---|
| [#1](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/1) | 9x9 | Full game: two walls, White invades at B5, two passes, B5 marked dead, both confirm, area scoring | **W+6.5** | 27 | [ConfirmDeadStones @ 1595506](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=5E8DABE82ACDF7909E96FED2288F2835D70BC5E29A96297334FD6C84C0303F16) |
| [#2](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/2) | 9x9 | Corner capture (B1, A1, A2 takes A1), then White resigns | **B+R** | 6 | [Resign @ 1595517](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=589A96BB93672B689EC648570EF9A86B77AD786022B61006D8B134F9E01BD632) |
| [#3](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/3) | 9x9 | Block clock of 3 blocks: White never answers, Black claims the timeout | **B+Time** | 4 | [ClaimTimeout @ 1595535](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=21C8EB2996CADC3904952CE47238C005CDC4AEC564FD795B543F0A00ED73AD26) |
| [#4](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/4) | 9x9 | Dead-stone dispute: Black's E5 marked dead, Black disputes, play resumes, both confirm | **W+7.5** | 14 | [ConfirmDeadStones @ 1595534](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=8976D5DE2A35C2C6878334FD2976CB5891F639F1B3763EFE3E5E59F3698DCF6D) |
| [#5](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/5) | 19x19 | 19x19 correspondence, 3 days per move, kept open on purpose and still being played (a move at least every 3 days) | **Active** (11 moves on 4 Dec) | 13 | [PlayMove @ 1627825](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=0A8BDA79923B295BB1CC52F350710347146A11388D897D909F4ECD6E12878A3F) |
| [#6](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/6) | 9x9 | Cup round 1: player 2 vs player 3, White resigns | **B+R** | 6 | [Resign @ 1595599](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=B389105F787784A3477D41669D8B9CDB4D9C78C0C75DA7BC20C8E41E1D576C9A) |
| [#7](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/7) | 9x9 | Cup round 2: player 2 vs deployer, Black resigns | **W+R** | 7 | [Resign @ 1595609](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=1DE12ABADC4969DFA4A259AE19D3FB75A4907D6E976992A785799450E6E6A5FA) |
| [#8](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/8) | 9x9 | Cup round 3: deployer vs player 3, two passes, scored on-chain | **W+7.5** | 12 | [ConfirmDeadStones @ 1595626](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=BDBA548F6CD005AC93104DF439465719EAE5123871D20E983CA4114215457498) |
| [#9](https://onyx.testnets.gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen:game/9) | 9x9 | Open 9x9 correspondence challenge (3 days per move, colors by lot): any account can accept it | **Open** | 1 | [CreateCorrespondenceChallenge @ 1595694](https://gnoscan.io/transactions/details?chainId=onyx-1&txhash=A2953D5645ECFE9A9629A17B5D9E91EF747478878E3CCE0F437C16AB04C58BB7) |

## Tournament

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
