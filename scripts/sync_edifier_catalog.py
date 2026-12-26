#!/usr/bin/env python3
"""Fetch, decrypt, normalize, validate, and diff Edifier online product & series catalogs.

Secrets MUST be provided via environment variables (never hardcoded):
  - EDIFIER_SIGN_KEY
  - EDIFIER_AES_KEY
  - EDIFIER_AES_IV
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

BASE_URL = "https://admin-app.edifier.com"
UA = "okhttp/4.9.3"
SUSPICIOUS_UUID_RE = re.compile(r"^0000(?:18|f[0-9a-f])[0-9a-f]{2}-0000-1000-8000-00805f9b34fb$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_xml_tag(text, tag: str) -> str:
    if not text:
        return ""
    m = re.search(rf"<{tag}>\s*(.*?)\s*</{tag}>", str(text), re.S)
    return m.group(1).strip() if m else ""


def parse_lang_tag(text):
    if not text:
        return "", ""
    zh = parse_xml_tag(text, "zh-CN")
    en = parse_xml_tag(text, "en-US")
    if not zh and "<" not in str(text):
        zh = str(text).strip()
    return zh, en


def parse_int_tag(text, tag: str, default_val: int = -1) -> int:
    raw = parse_xml_tag(text, tag)
    if not raw:
        return default_val
    try:
        return int(raw)
    except ValueError:
        return default_val


def make_sign(params: dict, sign_key: str) -> str:
    raw = "".join(f"{k}={params[k]}" for k in sorted(params.keys())) + sign_key
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def http_get_retry(url: str, headers: dict, timeout: int = 30, retries: int = 3) -> bytes:
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"GET failed after {retries} attempts: {last_err}")


def decrypt_aes_cbc(b64_payload: str, aes_key: str, aes_iv: str) -> bytes:
    key_bytes = aes_key.encode("utf-8")
    iv_bytes = aes_iv.encode("utf-8")
    # Match Java Base64.getMimeDecoder().decode()
    ct = base64.b64decode(re.sub(r"\s+", "", b64_payload))
    cipher = Cipher(algorithms.AES(key_bytes), modes.CBC(iv_bytes))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ct) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


def normalize_products(raw_products: list) -> list:
    out = []
    for p in raw_products:
        if not isinstance(p, dict):
            continue
        note = p.get("Note") or ""
        pv = parse_int_tag(note, "protocol-version", -1)
        enc = parse_int_tag(note, "encryption-method", -1)
        smart_talk = parse_int_tag(note, "smart-talk-protocol", -1)
        img_url = p.get("ProductImageLink") or ""

        guide_url = ""
        for oi in p.get("otherImages") or []:
            if not isinstance(oi, dict):
                continue
            tit = str(oi.get("tit", ""))
            if oi.get("type") == 3 or "操控" in tit or "control" in tit.lower():
                if oi.get("imgLink"):
                    guide_url = oi["imgLink"]
                    break
        if not guide_url:
            for oi in p.get("otherImages") or []:
                if isinstance(oi, dict) and oi.get("imgLink"):
                    guide_url = oi["imgLink"]
                    break

        color_variants = []
        for tw in p.get("TWSImages") or []:
            if not isinstance(tw, dict):
                continue
            color_variants.append({
                "color": str(tw.get("Color", "")).strip(),
                "product_url": tw.get("ProductImageLink") or "",
                "left_url": tw.get("LeftHeadPhoneImageLink") or "",
                "right_url": tw.get("RightHeadPhoneImageLink") or "",
                "case_url": tw.get("ChargeBinImageLink") or "",
            })

        top_l = p.get("LeftHeadPhoneImageLink") or ""
        top_r = p.get("RightHeadPhoneImageLink") or ""
        top_b = p.get("ChargeBinImageLink") or ""
        if not color_variants and (top_l or top_r or top_b):
            color_variants.append({
                "color": "default",
                "product_url": img_url,
                "left_url": top_l,
                "right_url": top_r,
                "case_url": top_b,
            })

        zh_desc, _ = parse_lang_tag(p.get("Description", ""))
        zh_pdesc, _ = parse_lang_tag(p.get("ProductDesc", ""))

        out.append({
            "id": int(p.get("id", 0) or 0),
            "name": p.get("ProductName") or p.get("Name") or "",
            "model": p.get("ProductModel") or p.get("ProductName") or "",
            "scheme": p.get("ProductScheme") or "",
            "headset_type": int(p.get("HeadsetType", 0) or 0),
            "is_tws": bool(p.get("IsTWS", False)),
            "series": p.get("Series") or [],
            "protocol_version": pv,
            "encryption_method": enc,
            "smart_talk": smart_talk,
            "spp_uuid": p.get("ProductSPPUuid") or "",
            "search_uuid": p.get("ProductSearchUuid") or "",
            "service_uuid": p.get("ProductServiceUuid") or "",
            "read_uuid": p.get("ProductReadUuid") or "",
            "write_uuid": p.get("ProductWriteUuid") or "",
            "image_url": img_url,
            "control_guide_url": guide_url,
            "manual_url": p.get("ProductManualLink") or "",
            "desc_zh": zh_desc,
            "highlights_zh": zh_pdesc,
            "color_variants": color_variants,
            "is_find": int(p.get("IsFind", 0) or 0),
            "is_notify": int(p.get("IsNotify", 0) or 0),
            "is_drainage": int(p.get("IsDrainage", 0) or 0),
            "is_voice_pack": int(p.get("IsVoicePacketSwitching", 0) or 0),
            "is_translation": int(p.get("IsSupportTranslation", 0) or 0),
            "is_qa": int(p.get("IsSupportQA", 0) or 0),
            "is_meeting": int(p.get("IsSupportMeeting", 0) or 0),
            "is_screen_setting": int(p.get("IsSupportScreenSetting", 0) or 0),
            "is_case_setting": int(p.get("IsSupportChargingCaseSetting", 0) or 0),
            "is_ai_eq": int(p.get("IsSupportAiEq", 0) or 0),
            "is_nearlink": int(p.get("IsNearLink", 0) or 0),
            "is_publish": bool(p.get("IsPublish", True)),
            "is_show": int(p.get("is_show", 1) or 0),
        })

    out.sort(key=lambda x: (0 if x["id"] == 610 else (1 if x["id"] == 383 else 2), str(x["name"]).lower(), x["id"]))
    return out


def normalize_series(all_series_by_skin: dict) -> list:
    by_id = {}
    for _, payload in all_series_by_skin.items():
        items = payload.get("data", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
        if not isinstance(items, list):
            continue
        for s in items:
            if not isinstance(s, dict):
                continue
            sid = s.get("series_id", s.get("id"))
            if sid is not None and sid not in by_id:
                by_id[sid] = s
    out = []
    for sid in sorted(by_id.keys()):
        s = by_id[sid]
        zh_name, en_name = parse_lang_tag(s.get("name", ""))
        zh_desc, _ = parse_lang_tag(s.get("description", ""))
        out.append({
            "series_id": int(sid),
            "id": int(s.get("id", sid)),
            "name_zh": zh_name or en_name or f"Series {sid}",
            "name_en": en_name or zh_name or f"Series {sid}",
            "desc_zh": zh_desc,
            "weight": int(s.get("weight", 0) or 0),
            "img_url": s.get("img") or "",
        })
    out.sort(key=lambda x: (-x["weight"], x["series_id"]))
    return out


def set_gh_output(key: str, value: str):
    out_file = os.environ.get("GITHUB_OUTPUT")
    if out_file:
        with open(out_file, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def build_pr_summary(old_products, new_products, old_series, new_series, known_ambiguous: set) -> str:
    old_by_id = {p["id"]: p for p in old_products}
    new_by_id = {p["id"]: p for p in new_products}
    added = [new_by_id[i] for i in sorted(set(new_by_id) - set(old_by_id))]
    removed = [old_by_id[i] for i in sorted(set(old_by_id) - set(new_by_id))]
    modified = []
    for i in sorted(set(old_by_id) & set(new_by_id)):
        if old_by_id[i] != new_by_id[i]:
            changed_keys = sorted(k for k in set(old_by_id[i]) | set(new_by_id[i]) if old_by_id[i].get(k) != new_by_id[i].get(k))
            modified.append((new_by_id[i], changed_keys))

    old_sids = {s["series_id"] for s in old_series}
    new_sids = {s["series_id"] for s in new_series}
    added_series = [s for s in new_series if s["series_id"] not in old_sids]

    suspicious = []
    for p in added + [m[0] for m in modified]:
        for field in ("search_uuid", "service_uuid"):
            u = str(p.get(field) or "").strip().lower()
            if u and SUSPICIOUS_UUID_RE.match(u) and u not in known_ambiguous:
                suspicious.append(f"`#{p['id']} {p['name']}`: `{field}={u}`")

    lines = [
        "## 自动同步漫步者线上配置目录",
        "",
        f"- **产品数量**：`{len(old_products)}` → `{len(new_products)}`（新增 `{len(added)}` / 移除 `{len(removed)}` / 变更 `{len(modified)}`）",
        f"- **系列数量**：`{len(old_series)}` → `{len(new_series)}`（新增 `{len(added_series)}`）",
        "",
    ]

    if suspicious:
        lines.append("> [!WARNING]")
        lines.append("> **检测到可能撞车的标准/泛用 BLE UUID（未在 `ble_filters.json` 黑名单中），请在合并前核查：**")
        for item in suspicious[:20]:
            lines.append(f"> - {item}")
        lines.append("")

    if added:
        lines.extend(["### 新增机型", "", "| ID | 名称 | 类型 | 协议 | 加密 | SPP UUID |", "| ---: | --- | --- | --- | --- | --- |"])
        for p in added[:50]:
            t = "TWS" if p["is_tws"] else ("头戴" if p["headset_type"] == 2 else str(p["headset_type"]))
            pv = f"V{p['protocol_version']}" if p["protocol_version"] > 0 else "AUTO"
            em = f"0x{p['encryption_method']:02X}" if p["encryption_method"] >= 0 else "AUTO"
            spp = "有" if p["spp_uuid"] else "无"
            lines.append(f"| {p['id']} | {p['name']} | {t} | {pv} | {em} | {spp} |")
        lines.append("")

    if removed:
        lines.extend(["### 移除机型", ""])
        for p in removed[:30]:
            lines.append(f"- `#{p['id']}` {p['name']}")
        lines.append("")

    if modified:
        lines.extend(["### 变更机型（前 40 条）", ""])
        for p, keys in modified[:40]:
            lines.append(f"- `#{p['id']} {p['name']}`：{', '.join(f'`{k}`' for k in keys)}")
        lines.append("")

    if added_series:
        lines.extend(["### 新增系列", ""])
        for s in added_series:
            lines.append(f"- `series_id={s['series_id']}` {s['name_zh']} ({s['name_en']})")
        lines.append("")

    lines.append("合并本 PR 后，`purge-cdn.yml` 会自动刷新 jsDelivr 缓存，所有客户端即可免重装热更新。")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog-dir", default=os.path.join("catalog", "v1"))
    parser.add_argument("--summary-out", default="")
    args = parser.parse_args()

    sign_key = os.environ.get("EDIFIER_SIGN_KEY", "")
    aes_key = os.environ.get("EDIFIER_AES_KEY", "")
    aes_iv = os.environ.get("EDIFIER_AES_IV", "")
    if not sign_key or not aes_key or not aes_iv:
        print("ERROR: EDIFIER_SIGN_KEY, EDIFIER_AES_KEY, and EDIFIER_AES_IV must be set in environment.", file=sys.stderr)
        return 1

    cdir = args.catalog_dir
    products_path = os.path.join(cdir, "products.json")
    series_path = os.path.join(cdir, "series.json")
    ble_path = os.path.join(cdir, "ble_filters.json")
    manifest_path = os.path.join(cdir, "manifest.json")

    old_products_bytes = open(products_path, "rb").read()
    old_series_bytes = open(series_path, "rb").read()
    ble_bytes = open(ble_path, "rb").read()
    old_products = json.loads(old_products_bytes.decode("utf-8"))
    old_series = json.loads(old_series_bytes.decode("utf-8"))
    ble_obj = json.loads(ble_bytes.decode("utf-8"))
    known_amb = {u.lower() for u in ble_obj.get("ambiguous_ble_uuids", [])}

    # 1. Fetch & decrypt online products
    ts = f"{int(time.time()):010d}"
    sign = make_sign({"timestamp": ts, "os": 1}, sign_key)
    q = urllib.parse.urlencode({"timestamp": ts, "sign": sign, "os": 1})
    prod_url = f"{BASE_URL}/home/api/v1/encrypt-products?{q}"
    raw_env = json.loads(http_get_retry(prod_url, {"Authorization": "", "User-Agent": UA}, timeout=60).decode("utf-8"))
    b64_data = str(raw_env.get("data") or "").strip()
    if not b64_data:
        raise RuntimeError(f"Empty products data envelope (code={raw_env.get('code')})")
    dec_bytes = decrypt_aes_cbc(b64_data, aes_key, aes_iv)
    online_raw = json.loads(dec_bytes.decode("utf-8"))
    if isinstance(online_raw, dict):
        online_list = online_raw.get("data") or online_raw.get("products") or list(online_raw.values())
    else:
        online_list = online_raw

    new_products = normalize_products(online_list)
    if len(new_products) < max(300, int(len(old_products) * 0.90)):
        raise RuntimeError(f"Guardrail aborted: product count dropped ({len(old_products)} -> {len(new_products)})")
    if not any(p["id"] == 610 and p["protocol_version"] == 2 and p["spp_uuid"] for p in new_products):
        raise RuntimeError("Guardrail aborted: benchmark product #610 (Fit900NB Turbo) missing or malformed")

    # 2. Fetch online series (skins 1..5)
    all_series = {}
    for skin in (1, 2, 3, 4, 5):
        sq = urllib.parse.urlencode({"app": 1, "skin": skin, "version": 2})
        s_url = f"{BASE_URL}/edifier_provider/public/getSeriesForApp?{sq}"
        try:
            s_bytes = http_get_retry(s_url, {"User-Agent": UA}, timeout=20, retries=2)
            all_series[str(skin)] = json.loads(s_bytes.decode("utf-8"))
        except Exception:
            pass
    new_series = normalize_series(all_series) if all_series else old_series
    if len(new_series) < 15:
        new_series = old_series

    new_products_bytes = json.dumps(new_products, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    new_series_bytes = json.dumps(new_series, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    changed = (new_products_bytes != old_products_bytes) or (new_series_bytes != old_series_bytes)
    print(f"Sync check complete: products={len(new_products)}, series={len(new_series)}, changed={changed}")
    if not changed:
        set_gh_output("has_changes", "false")
        return 0

    with open(products_path, "wb") as f:
        f.write(new_products_bytes)
    with open(series_path, "wb") as f:
        f.write(new_series_bytes)

    manifest = {
        "schema_version": 1,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "product_count": len(new_products),
        "series_count": len(new_series),
        "products_sha256": sha256_bytes(new_products_bytes),
        "series_sha256": sha256_bytes(new_series_bytes),
        "ble_filters_sha256": sha256_bytes(ble_bytes),
    }
    with open(manifest_path, "wb") as f:
        f.write((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    if args.summary_out:
        summary = build_pr_summary(old_products, new_products, old_series, new_series, known_amb)
        with open(args.summary_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(summary)

    set_gh_output("has_changes", "true")
    set_gh_output("product_count", str(len(new_products)))
    set_gh_output("series_count", str(len(new_series)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
