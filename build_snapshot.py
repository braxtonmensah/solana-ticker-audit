"""Build a derived, static audit of CoinGecko's Solana mint registry."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


REGISTRY_URL = "https://api.coingecko.com/api/v3/coins/list?include_platform=true"
SOLANA_RPC = "https://api.mainnet.solana.com"
MINT_PATTERN = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def audit_registry(records):
    symbols = defaultdict(lambda: defaultdict(list))
    skipped = 0
    for record in records:
        mint = (record.get("platforms") or {}).get("solana", "").strip()
        if not mint:
            continue
        symbol = (record.get("symbol") or "").strip().casefold()
        if not (symbol and MINT_PATTERN.fullmatch(mint)):
            skipped += 1
            continue
        symbols[symbol][mint].append({"id": record["id"], "name": record["name"]})

    collisions = []
    for symbol, mints in symbols.items():
        if len(mints) < 2:
            continue
        collisions.append(
            {
                "symbol": symbol,
                "mints": [
                    {"address": address, "listings": sorted(listings, key=lambda coin: coin["id"])}
                    for address, listings in sorted(mints.items())
                ],
                "cross_mint_pairs": len(mints) * (len(mints) - 1),
            }
        )

    collisions.sort(key=lambda group: (-len(group["mints"]), group["symbol"]))
    exact_pairs = sum(len(mints) for mints in symbols.values())
    cross_mint_pairs = sum(group["cross_mint_pairs"] for group in collisions)
    return {
        "symbol_count": len(symbols),
        "token_symbol_memberships": exact_pairs,
        "collision_count": len(collisions),
        "affected_memberships": sum(len(group["mints"]) for group in collisions),
        "cross_mint_pairs": cross_mint_pairs,
        "excluded_listing_rows": skipped,
        "collisions": collisions,
    }


def verify_mints(data, symbols):
    addresses = sorted(
        {
            mint["address"]
            for group in data["collisions"]
            if group["symbol"] in symbols
            for mint in group["mints"]
        }
    )
    if not addresses or len(addresses) > 100:
        raise ValueError("Mint verification needs between 1 and 100 matching addresses")

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getMultipleAccounts",
        "params": [addresses, {"encoding": "jsonParsed", "commitment": "finalized"}],
    }
    request = Request(
        SOLANA_RPC, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urlopen(request, timeout=25) as response:
        result = json.load(response)
    if "error" in result:
        raise ValueError(f"Unable to verify Solana mint accounts ({result['error']['code']})")

    accounts = result["result"]
    statuses = {}
    for address, account in zip(addresses, accounts["value"], strict=True):
        if account is None:
            statuses[address] = "Account absent"
            continue
        parsed = account["data"]
        mint = isinstance(parsed, dict) and parsed.get("parsed", {}).get("type") == "mint"
        statuses[address] = "Mint confirmed" if mint else "Mint type unconfirmed"
    return {"slot": accounts["context"]["slot"], "statuses": statuses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, help="Use an existing CoinGecko registry response")
    parser.add_argument(
        "--verify-symbol", action="append", default=[], help="Verify mint type on Solana mainnet"
    )
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("dist") / "snapshot.json"
    )
    args = parser.parse_args()
    if args.registry:
        raw = args.registry.read_bytes()
        observed = datetime.fromtimestamp(args.registry.stat().st_mtime, timezone.utc)
    else:
        request = Request(REGISTRY_URL, headers={"Accept": "application/json"})
        with urlopen(request, timeout=25) as response:
            raw = response.read()
        observed = datetime.now(timezone.utc)

    entries = json.loads(raw)
    if not isinstance(entries, list):
        raise ValueError("Expected the CoinGecko coin registry list")
    data = audit_registry(entries)
    if not data["symbol_count"]:
        raise ValueError("The registry returned no Solana mint addresses")
    data.update(
        {
            "observed_utc": observed.isoformat(timespec="seconds"),
            "source": REGISTRY_URL,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
        }
    )
    if args.verify_symbol:
        symbols = {value.strip().casefold() for value in args.verify_symbol}
        data["solana_verification"] = verify_mints(data, symbols)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    temporary.replace(args.output)
    summary = {key: value for key, value in data.items() if key not in {"collisions", "solana_verification"}}
    if args.verify_symbol:
        summary["verified_mints"] = sum(
            status == "Mint confirmed" for status in data["solana_verification"]["statuses"].values()
        )
        summary["checked_mints"] = len(data["solana_verification"]["statuses"])
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
