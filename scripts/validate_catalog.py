#!/usr/bin/env python3
"""Validate catalog/v1 runtime contracts, SHA-256 checksums, and BLE UUID hygiene."""
import argparse
import hashlib
import json
import os
import re
import sys

ASSET_KEYS = {
    "bundled_asset",
    "control_guide_asset",
    "product_asset",
    "left_asset",
    "right_asset",
    "case_asset",
}
SUSPICIOUS_UUID_RE = re.compile(r"^0000(?:18|f[0-9a-f])[0-9a-f]{2}-0000-1000-8000-00805f9b34fb$")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_asset_keys(obj, path="$"):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ASSET_KEYS:
                found.append(f"{path}.{k}")
            found.extend(find_asset_keys(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(find_asset_keys(item, f"{path}[{idx}]"))
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog-dir", default=os.path.join("catalog", "v1"))
    parser.add_argument("--baseline", default=None, help="Optional baseline products.json to guard against >10% drop")
    args = parser.parse_args()

    cdir = args.catalog_dir
    manifest_path = os.path.join(cdir, "manifest.json")
    products_path = os.path.join(cdir, "products.json")
    series_path = os.path.join(cdir, "series.json")
    ble_path = os.path.join(cdir, "ble_filters.json")

    for p in (manifest_path, products_path, series_path, ble_path):
        if not os.path.isfile(p):
            print(f"ERROR: Missing required file: {p}", file=sys.stderr)
            return 1

    manifest = json.load(open(manifest_path, "r", encoding="utf-8"))
    products = json.load(open(products_path, "r", encoding="utf-8"))
    series = json.load(open(series_path, "r", encoding="utf-8"))
    ble = json.load(open(ble_path, "r", encoding="utf-8"))

    errors = []

    if manifest.get("schema_version") != 1:
        errors.append(f"manifest.schema_version must be 1, got {manifest.get('schema_version')}")
    if not isinstance(products, list) or len(products) < 300:
        errors.append(f"products.json count too low: {len(products) if isinstance(products, list) else type(products)}")
    if not isinstance(series, list) or len(series) < 15:
        errors.append(f"series.json count too low: {len(series) if isinstance(series, list) else type(series)}")

    if manifest.get("product_count") != len(products):
        errors.append(f"manifest.product_count ({manifest.get('product_count')}) != len(products) ({len(products)})")
    if manifest.get("series_count") != len(series):
        errors.append(f"manifest.series_count ({manifest.get('series_count')}) != len(series) ({len(series)})")

    checks = [
        ("products_sha256", products_path),
        ("series_sha256", series_path),
        ("ble_filters_sha256", ble_path),
    ]
    for field, fp in checks:
        actual = sha256_file(fp)
        expected = manifest.get(field)
        if actual != expected:
            errors.append(f"{field} mismatch: manifest={expected} actual={actual}")

    # Ensure zero client-private *_asset fields leaked into shared catalog
    leaked = find_asset_keys(products, "products") + find_asset_keys(series, "series")
    if leaked:
        errors.append(f"Found client-private asset fields in shared catalog (first 5): {leaked[:5]}")

    # Benchmark product #610 (Fit900NB Turbo)
    by_id = {p.get("id"): p for p in products if isinstance(p, dict)}
    fit900 = by_id.get(610)
    if not fit900:
        errors.append("Benchmark product #610 (Fit900NB Turbo) missing from products.json")
    else:
        if fit900.get("protocol_version") != 2:
            errors.append(f"Product #610 protocol_version expected 2, got {fit900.get('protocol_version')}")
        if not fit900.get("spp_uuid"):
            errors.append("Product #610 spp_uuid is empty")

    # Baseline drop guardrail
    if args.baseline and os.path.isfile(args.baseline):
        base_products = json.load(open(args.baseline, "r", encoding="utf-8"))
        floor = int(len(base_products) * 0.90)
        if len(products) < floor:
            errors.append(f"products.json dropped >10% vs baseline: {len(products)} < {floor} (baseline={len(base_products)})")

    # BLE filters shape
    for req_key in ("edifier_ouis", "ambiguous_ble_uuids", "generic_non_model_names", "safe_name_prefixes", "excluded_competitor_prefixes"):
        val = ble.get(req_key)
        if not isinstance(val, list) or len(val) == 0:
            errors.append(f"ble_filters.json missing or empty array: {req_key}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    # Non-blocking warning: check for suspicious standard BLE UUIDs not yet in ambiguous_ble_uuids
    known_amb = {u.lower() for u in ble.get("ambiguous_ble_uuids", [])}
    warnings = []
    for p in products:
        for field in ("search_uuid", "service_uuid"):
            u = str(p.get(field) or "").strip().lower()
            if u and SUSPICIOUS_UUID_RE.match(u) and u not in known_amb:
                warnings.append(f"#{p.get('id')} {p.get('name')}: {field}={u}")

    print(f"VALID: {len(products)} products, {len(series)} series, all SHA-256 checksums matched, 0 leaked asset fields.")
    if warnings:
        print(f"WARN: {len(warnings)} standard/suspicious BLE UUID(s) not listed in ble_filters.json:")
        for w in warnings[:20]:
            print(f"  - {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
