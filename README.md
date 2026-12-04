# Solana Ticker Audit

A read-only tool for finding where one symbol identifies several mint addresses. It shows which CoinGecko listings share a Solana symbol and how many cross-mint pairs a symbol-only join can produce.

[Live demo](https://braxtonmensah.github.io/solana-ticker-audit/) · [26-second walkthrough](https://braxtonmensah.github.io/solana-ticker-audit/dist/demo.mp4)

![Registry overview and the PEPE collision](screenshots/overview.jpg)

![CAT collision with mint types verified on Solana](screenshots/cat.jpg)

![Lookup by exact mint address](screenshots/mint.jpg)

## Run locally

From this directory, run `python -m http.server 8129 --bind 127.0.0.1 --directory dist` and open [localhost:8129](http://127.0.0.1:8129). Search by symbol or paste an exact, case-sensitive mint address. The dated snapshot loads without calling CoinGecko or Solana from the browser.

Refresh the snapshot with `python build_snapshot.py --verify-symbol pepe --verify-symbol cat`. Omit both verification options to refresh with only CoinGecko. To use a saved API response, pass `--registry path/to/response.json`.

## How CoinGecko API is used

The builder reads the public coin registry with `include_platform=true`. It retains listings that have a Solana mint, groups trimmed and case-folded symbols, and deduplicates exact addresses within each symbol. It records a SHA-256 hash of the source response. The generated site contains an index of collisions, aggregate counts, and links back to the corresponding listings. Coverage follows the CoinGecko registry. [CoinGecko API](https://www.coingecko.com/en/api) · [Endpoint](https://docs.coingecko.com/reference/coins-list)

## How Solana is used

The mint address identifies a token on Solana. For the two largest collision groups, the snapshot verifies mint account types at a finalized mainnet slot via the read-only `getMultipleAccounts` RPC call. The interface links the individual mint addresses to Solscan. [Solana RPC method](https://solana.com/developers/docs/rpc/http/getmultipleaccounts)

## Snapshot and interpretation

The December 3, 2026 snapshot contains 6,151 symbols and 7,026 distinct symbol–mint memberships. Of these symbols, 603 map to more than one mint. A self-join on the symbol column creates 2,610 cross-mint pairs. These are potential mismatches in this defined join. For PEPE, ten mint addresses produce 100 candidate pairs and ten exact matches. All 17 addresses checked for PEPE and CAT were confirmed as Solana mints.

## Joining two registries by ticker

Joining the December 3 CoinGecko snapshot to the archived Solana Labs token list by normalized ticker produces 2,231 candidate rows across 1,075 shared tickers. Of those rows, 2,103 pair different mint addresses (94.3%). For CAT alone, all 28 ticker-matched rows pair different mints. An exact, case-sensitive address join finds 144 shared mints, including 16 for which the sources share no ticker.

The archive was last updated in June 2022. The sampling dates and registry coverage differ, so the counts measure this specific join of two historical inputs. An integration can use the network and exact mint as its primary identifier and offer a ticker as a lookup label.

Run `python compare_registries.py --coingecko path/to/coingecko.json --solana-archive path/to/solana.tokenlist.json` to calculate the counts and source hashes. The CoinGecko response was retrieved December 3, 2026 at 23:55:05 UTC and has SHA-256 `b9c3d20e9929e3cc502a185ad98dbc1f14b43134e104aa75a6e63791bad66c5f`. The Solana Labs source has SHA-256 `93205218598ff7ff729555c96d4ed7e050641e686c3987817a1cf80b7c495454`. [CoinGecko registry endpoint](https://docs.coingecko.com/reference/coins-list) · [Pinned Solana Labs list](https://github.com/solana-labs/token-list/blob/79b65b79394e1694b8c0c16ae1bc185d5a9f3520/src/tokens/solana.tokenlist.json)
