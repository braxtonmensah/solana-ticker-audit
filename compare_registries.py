"""Measure ticker-only record matches across two public Solana mint registries."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from build_snapshot import MINT_PATTERN


def group_mints(records):
    categories = defaultdict(set)
    for label, address in records:
        symbol = (label or "").strip().casefold()
        mint = (address or "").strip()
        if symbol and MINT_PATTERN.fullmatch(mint):
            categories[symbol].add(mint)
    return categories


def load_source(path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def compare(current, archive):
    common_symbols = current.keys() & archive.keys()
    symbol_rows = []
    for symbol in common_symbols:
        left, right = current[symbol], archive[symbol]
        candidate_pairs = len(left) * len(right)
        mint_matches = len(left & right)
        symbol_rows.append(
            {
                "symbol": symbol,
                "current_mints": len(left),
                "archived_mints": len(right),
                "mint_matches_within_symbol": mint_matches,
                "symbol_pairs": candidate_pairs,
                "cross_mint_pairs": candidate_pairs - mint_matches,
            }
        )
    symbol_rows.sort(key=lambda row: (-row["cross_mint_pairs"], row["symbol"]))
    current_addresses = set().union(*current.values())
    archived_addresses = set().union(*archive.values())
    addresses_with_shared_label = set().union(
        *(current[symbol] & archive[symbol] for symbol in common_symbols)
    )
    return {
        "current_symbols": len(current),
        "archived_symbols": len(archive),
        "shared_symbols": len(common_symbols),
        "symbol_join_pairs": sum(row["symbol_pairs"] for row in symbol_rows),
        "symbol_join_cross_mint_pairs": sum(row["cross_mint_pairs"] for row in symbol_rows),
        "exact_mints_shared_by_both": len(current_addresses & archived_addresses),
        "shared_mints_with_no_shared_symbol": len(
            (current_addresses & archived_addresses) - addresses_with_shared_label
        ),
        "largest_collision_groups": symbol_rows[:8],
    }


def main():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--coingecko", type=Path, required=True)
    command.add_argument("--solana-archive", type=Path, required=True)
    args = command.parse_args()
    cg, cg_digest = load_source(args.coingecko)
    historical, historical_digest = load_source(args.solana_archive)
    current = group_mints(
        (coin["symbol"], (coin.get("platforms") or {}).get("solana"))
        for coin in cg
    )
    archive = group_mints(
        (token["symbol"], token["address"])
        for token in historical["tokens"]
        if token["chainId"] == 101
    )
    if not current or not archive:
        raise ValueError("Both files must contain Solana mainnet mint records")
    report = compare(current, archive)
    report["source_sha256"] = {"coingecko": cg_digest, "solana_archive": historical_digest}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
