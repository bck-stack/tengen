# Testnet Deployment & Match Verification

## Target Network (Onyx / Test17)
- **Chain ID:** `onyx-1`
- **RPC Endpoint:** `https://rpc.latest.testnets.gno.land:443`
- **Web UI (gnoweb):** `https://latest.testnets.gno.land`
- **Explorer (gnoscan):** `https://gnoscan.io`
- **Faucet:** `https://faucet.gno.land` (requires human reCAPTCHA verification)

## Package & Realm Paths
- Pure package: `gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban`
- Game realm: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen`
- Daily tsumego realm: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily`
- Tournaments realm: `gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup`

## Deployment Commands
Once `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl` is funded via `https://faucet.gno.land`:

```sh
gnokey maketx addpkg \
  -pkgpath "gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban" \
  -pkgdir ./p/goban \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote https://rpc.latest.testnets.gno.land:443 tengen_deployer

gnokey maketx addpkg \
  -pkgpath "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen" \
  -pkgdir ./r/tengen \
  -gas-fee 1000000ugnot -gas-wanted 25000000 \
  -chainid onyx-1 -remote https://rpc.latest.testnets.gno.land:443 tengen_deployer

gnokey maketx addpkg \
  -pkgpath "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/daily" \
  -pkgdir ./r/daily \
  -gas-fee 1000000ugnot -gas-wanted 25000000 \
  -chainid onyx-1 -remote https://rpc.latest.testnets.gno.land:443 tengen_deployer

gnokey maketx addpkg \
  -pkgpath "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen/cup" \
  -pkgdir ./r/cup \
  -gas-fee 1000000ugnot -gas-wanted 25000000 \
  -chainid onyx-1 -remote https://rpc.latest.testnets.gno.land:443 tengen_deployer
```

## Status
- **Onyx testnet (`onyx-1`):** Pending human faucet funding at `https://faucet.gno.land` (Google reCAPTCHA protected; deployer `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl` and player 2 `g138lcdzqvfz8t3tnp8qh953qqtv5p3v7n5aemql` currently have `0 ugnot`).
- **Local `gnodev` chain (`dev`):** All packages deployed and verified across 93+ blocks with 5 complete two-account matches (`tengen_deployer` vs `tengen_p2`) and daily tsumego solves.

## Verified 5-Game Match Suite (`gnodev` Local Chain)

| Game | Size | Scenario | Result | Finalizing Tx Hash (Local `dev`) | Finalizing Gas Used |
|---|---|---|---|---|---|
| #1 | 19x19 | Full game with dead-stone marking & Chinese area score | `W+6.5` | `xaUIvZIMMRjPuAas7nINSvZENJJdtVad0YNVnIva6sE=` | `47,635,752` |
| #2 | 9x9 | Corner capture (`B1`, `A1`, `A2`) & Chinese area score | `W+4.5` | `0TFvPrOOgWUHlAQqT3GodQHq078OG+B+q+oItRQJ9IA=` | `16,969,602` |
| #3 | 9x9 | Resignation (`Resign`) | `W+R` | `liNj91jA2oXBxnCyM5y9WxkqbyKBm0+Uanbkd0gBvyc=` | `10,952,928` |
| #4 | 9x9 | Dead-stone dispute (`DisputeDeadStones`), resume play & score | `W+6.5` | `gNLF880qhUhoALi08duochbvd1Y8w2S1Tr+Fd4DMWqg=` | `17,181,903` |
| #5 | 9x9 | Block timeout expiration & `ClaimTimeout` (`timeoutBlocks=2`) | `B+Time` | `JeN2i6jo1i/+GmZsLYcJcl/y1empoxw28e4rK0BmSM4=` | `11,350,281` |

Post-match Elo ladder (`gnodev`):
- `#1`: `g138lcdzqvfz8t3tnp8qh953qqtv5p3v7n5aemql` — **1535** (`4-1-0`)
- `#2`: `g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl` — **1465** (`1-4-0`)
