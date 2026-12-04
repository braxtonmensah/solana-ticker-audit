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
