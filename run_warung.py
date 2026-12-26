#!/usr/bin/env python3
"""Interactive multilingual ReAct Warung Nirmala AI Agent (zero extra packages).

Usage:
    ./run                                      # start interactive multi-turn AI chat
    ./run --demo                               # run automated multi-turn demo
    ./run --check                              # run.py --check
    ./run "permisi mbak, makanan murah mana?"  # single-turn question
    ./run --live                               # try live Strands LLM first
"""

import argparse
import asyncio
import difflib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from run import load_env
from tools.get_current_date import get_current_date
from tools.list_food import list_food
from tools.my_tool import (
    _best_coupon_for,
    _find_member,
    _load_members,
    _parse_price,
    recommend_member_combo,
)
from tools.search_menu import search_menu
import warung_tui as tui

ROOT = Path(__file__).resolve().parent

# Weighted language vocabularies (fixing shared words like "mas"/"mbak"/"murah").
JV_STRONG = {
    "kulo", "kula", "tumbas", "opo", "wae", "bae", "sing", "karo", "duwit", "duwitku",
    "enake", "pesen", "piro", "pira", "regane", "mangan", "ngombe", "anyar", "matur",
    "nuwun", "nggih", "piye", "ora", "iso", "isoh", "nek", "yen", "iki", "kuwi",
    "saged", "sampeyan", "dino", "dina", "pedes", "legi", "durung", "tau", "njajal",
    "nganggo", "kanggo", "panganan", "ombenan", "lare", "ndelok", "kabeh", "siji", "loro",
    "telu", "papat", "limo", "mbayar", "bayare", "pinten", "nopo", "pun", "sampun",
}
JV_LIGHT = {"aku", "kowe", "monggo", "mas", "mbak", "golek", "gawe"}

ID_STRONG = {
    "saya", "permisi", "mau", "ingin", "beli", "makanan", "minuman", "yang", "mana",
    "berapa", "tidak", "bisa", "sudah", "kalau", "tolong", "dong", "gimana",
    "bagaimana", "terima", "kasih", "makasih", "untuk", "buat", "dengan", "pakai",
    "poin", "kupon", "rekomendasi", "paket", "hemat", "daftar", "semua", "pedas",
    "manis", "baru", "belum", "pernah", "ubah", "ganti", "tambah", "hapus", "batal",
    "bayar", "pesan", "pesanan", "harganya", "harga", "termurah", "termahal", "murah",
    "mahal", "cari", "coba", "ada", "aja", "saja", "cuma", "bawah", "kurang", "lebih",
    "enak", "ya", "deh", "nih", "kok", "sama", "satu", "dua", "tiga", "empat", "lima",
}
ID_LIGHT = {"halo", "hai", "menu", "budget", "uang", "hari", "tanggal", "favorit", "camilan"}

EN_STRONG = {
    "i", "im", "my", "me", "want", "buy", "order", "recommend", "combo", "meal",
    "points", "coupon", "spicy", "sweet", "new", "never", "ordered", "before", "what",
    "today", "date", "food", "dishes", "have", "please", "with", "under", "for",
    "hello", "hi", "thanks", "thank", "change", "try", "something", "favorite",
    "favourite", "show", "list", "give", "how", "much", "can", "you", "other",
    "cheap", "cheapest", "affordable", "expensive", "price", "cost", "drink", "drinks",
    "snack", "snacks", "checkout", "pay", "bill", "receipt", "cart", "add", "remove",
    "cancel", "the", "is", "are", "this", "that", "one", "two", "three",
}

CRAVING_MAP = {
    "pedas": "spicy",
    "pedes": "spicy",
    "manis": "sweet",
    "legi": "sweet",
    "ayam": "chicken",
    "goreng": "fried",
    "bakar": "grilled",
    "hangat": "hot",
    "panas": "hot",
    "kopi": "coffee",
    "teh": "tea",
    "jahe": "ginger",
    "sapi": "beef",
    "bakso": "meatballs",
    "sayur": "vegetable",
    "pisang": "banana",
    "keju": "cheese",
    "tempe": "tempeh",
    "udang": "shrimp",
    "jeruk": "orange",
    "kuah": "broth soup",
    "soto": "soup chicken",
    "mie": "noodles",
    "nasi": "rice",
    "gurih": "savoury",
    "renyah": "crispy",
    "krispi": "crispy",
    "segar": "fresh",
    "es": "iced",
    "dingin": "iced",
    "kacang": "peanut",
    "telur": "egg",
    "camilan": "snack",
    "snack": "snack",
}

QTY_WORDS = {
    "satu": 1, "se": 1, "siji": 1, "one": 1, "a": 1,
    "dua": 2, "loro": 2, "two": 2,
    "tiga": 3, "telu": 3, "three": 3,
    "empat": 4, "papat": 4, "four": 4,
    "lima": 5, "limo": 5, "five": 5,
}

# Common Indonesian/Javanese/English phonetic spellings, slang & chat shorthand.
SLANG_PHONETIC_MAP = {
    # Indonesian / Javanese shorthand & pronunciation
    "mba": "mbak",
    "mz": "mas",
    "permis": "permisi",
    "prmis": "permisi",
    "helo": "halo",
    "hlo": "halo",
    "yg": "yang",
    "dgn": "dengan",
    "sm": "sama",
    "utk": "untuk",
    "blm": "belum",
    "udh": "sudah",
    "sdh": "sudah",
    "brp": "berapa",
    "hrg": "harga",
    "hrga": "harga",
    "mkn": "makanan",
    "mknan": "makanan",
    "mkanan": "makanan",
    "mnm": "minuman",
    "mnman": "minuman",
    "minumn": "minuman",
    "cmln": "camilan",
    "cemilan": "camilan",
    "murh": "murah",
    "mura": "murah",
    "mhal": "mahal",
    "bli": "beli",
    "blii": "beli",
    "psn": "pesan",
    "psen": "pesen",
    "tmbas": "tumbas",
    "tumbs": "tumbas",
    "tmbh": "tambah",
    "tmbah": "tambah",
    "hps": "hapus",
    "btl": "batal",
    "byr": "bayar",
    "byar": "bayar",
    "mbyr": "mbayar",
    "rekom": "rekomendasi",
    "rekomend": "rekomendasi",
    "rekomendai": "rekomendasi",
    "pkt": "paket",
    "hmat": "hemat",
    "bjet": "budget",
    "bajet": "budget",
    "badget": "budget",
    "bujet": "budget",
    "duwt": "duwit",
    "duit": "duwit",
    "duitku": "duwitku",
    "kupon": "kupon",
    "kopon": "kupon",
    "mmber": "member",
    "membr": "member",
    "pds": "pedas",
    "peds": "pedas",
    "mns": "manis",
    "trims": "terima kasih",
    "makasi": "makasih",
    "mksh": "makasih",
    "thx": "thanks",
    "tengkyu": "thanks",
    "tgl": "tanggal",
    "dftr": "daftar",
    "mnu": "menu",
    # Popular Indonesian dish abbreviations & phonetic spellings
    "nasgor": "nasi goreng",
    "nasgoren": "nasi goreng",
    "migor": "mie goreng",
    "miegor": "mie goreng",
    "esteh": "es teh",
    "esjeruk": "es jeruk",
    "aybak": "ayam bakar",
    "aygor": "ayam goreng",
    "nasduk": "nasi uduk",
    "bks": "bakso",
    "baso": "bakso",
    "mndoan": "mendoan",
    "tempeh": "tempe",
    "pisgor": "pisang goreng",
    "krupuk": "kerupuk",
    "gadogado": "gado gado",
    "gdogdo": "gado gado",
    "wedng": "wedang",
    # English phonetic / common typos
    "wnt": "want",
    "wan": "want",
    "somthing": "something",
    "smthing": "something",
    "spisy": "spicy",
    "spaisi": "spicy",
    "speicy": "spicy",
    "swit": "sweet",
    "chiken": "chicken",
    "ciken": "chicken",
    "chekout": "checkout",
    "cekout": "checkout",
    "chep": "cheap",
    "chip": "cheap",
    "chepest": "cheapest",
    "chipest": "cheapest",
    "kofi": "coffee",
    "cofee": "coffee",
    "coffe": "coffee",
    "fovorite": "favorite",
    "favorit": "favorit",
    "recomend": "recommend",
    "rekommend": "recommend",
    "kombo": "combo",
    "drnk": "drink",
    "drnks": "drinks",
    "snak": "snack",
    "snaks": "snacks",
    "fod": "food",
    "plz": "please",
    "pls": "please",
    "wat": "what",
    "wht": "what",
    "tody": "today",
    "meny": "menu",
    "menue": "menu",
}

MENU_WORDS = {
    "nasi", "goreng", "spesial", "mie", "jawa", "ayam", "bakar", "kecap",
    "lengkuas", "soto", "gado", "bakso", "sapi", "uduk", "telur", "teh",
    "manis", "jeruk", "wedang", "jahe", "kopi", "tubruk", "tempe", "mendoan",
    "pisang", "keju", "bakwan", "sayur", "kerupuk", "udang",
}

CANONICAL_VOCAB = sorted(
    {
        w
        for w in (
            JV_STRONG | JV_LIGHT | ID_STRONG | ID_LIGHT | EN_STRONG
            | set(CRAVING_MAP.keys()) | set(CRAVING_MAP.values()) | MENU_WORDS
        )
        if " " not in w and len(w) >= 3
    }
)


def _squash_repeats(word: str) -> str:
    """Collapse stretched chat letters like 'pedessss' -> 'pedes', 'halooo' -> 'halo'."""
    squashed = re.sub(r"(.)\1{2,}", r"\1", word)
    # Also handle double final letter on words not naturally ending in double letters.
    if len(squashed) >= 4 and squashed[-1] == squashed[-2] and squashed not in CANONICAL_VOCAB:
        candidate = squashed[:-1]
        if candidate in CANONICAL_VOCAB or candidate in SLANG_PHONETIC_MAP:
            return candidate
    return squashed


def normalize_user_text(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Correct typos, stretched letters, and phonetic spellings while preserving IDs & numbers."""
    corrections: list[tuple[str, str]] = []
    # Fix sloppy member ID typos like "mrm-001", "nrm 1", "nrm01" -> "NRM-001".
    fixed = re.sub(
        r"\b[nm]rm[- ]?0*(\d{1,3})\b",
        lambda m: f"NRM-{int(m.group(1)):03d}",
        text,
        flags=re.IGNORECASE,
    )

    tokens = re.findall(r"[A-Za-z0-9-]+|[^A-Za-z0-9-]+", fixed)
    out_tokens: list[str] = []

    for tok in tokens:
        if not tok[0].isalpha() or re.fullmatch(r"NRM-\d{3}", tok, re.IGNORECASE):
            out_tokens.append(tok)
            continue

        low = tok.lower()
        squashed = _squash_repeats(low)

        if squashed in SLANG_PHONETIC_MAP:
            repl = SLANG_PHONETIC_MAP[squashed]
            if repl != low:
                corrections.append((tok, repl))
            out_tokens.append(repl)
            continue

        if squashed in CANONICAL_VOCAB or len(squashed) < 4:
            if squashed != low:
                corrections.append((tok, squashed))
            out_tokens.append(squashed)
            continue

        # Fuzzy match misspelled / wrongly pronounced words (length >= 4).
        # Skip likely member names so we don't mangle human names into food words.
        member_tokens = {
            part.lower()
            for m in _load_members()["members"]
            for part in m["name"].split()
        }
        if squashed in member_tokens or difflib.get_close_matches(squashed, member_tokens, n=1, cutoff=0.82):
            out_tokens.append(tok)
            continue

        matches = difflib.get_close_matches(squashed, CANONICAL_VOCAB, n=1, cutoff=0.78)
        if matches:
            best = matches[0]
            # Extra safety: first letter should usually match OR similarity >= 0.85 to avoid false swaps.
            ratio = difflib.SequenceMatcher(None, squashed, best).ratio()
            if best[0] == squashed[0] or ratio >= 0.85:
                if best != low:
                    corrections.append((tok, best))
                out_tokens.append(best)
                continue

        out_tokens.append(tok)

    return "".join(out_tokens), corrections


def detect_language(text: str, default: str = "id") -> str:
    """Weighted language detection: 'jv' (Basa Jawa), 'id' (Bahasa Indonesia), 'en' (English)."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    if not words:
        return default

    jv_score = 2 * len(words & JV_STRONG) + len(words & JV_LIGHT)
    id_score = 2 * len(words & ID_STRONG) + len(words & ID_LIGHT)
    en_score = 2 * len(words & EN_STRONG)

    # Strong Javanese markers only win if JV genuinely beats or ties strong Indonesian.
    if jv_score > 0 and jv_score >= id_score and jv_score >= en_score and (words & JV_STRONG):
        return "jv"
    if en_score > id_score and en_score > jv_score:
        return "en"
    if id_score > 0:
        return "id"
    if jv_score > 0:
        return "jv"
    return default


def _lang_name(lang: str) -> str:
    return {"id": "Bahasa Indonesia", "jv": "Basa Jawa", "en": "English"}.get(lang, "Bahasa Indonesia")


def _fmt_rp(amount: int) -> str:
    return f"Rp {amount:,}".replace(",", ".")


def _extract_member_id(text: str, allow_bare_number: bool = False) -> str | None:
    match = re.search(r"\b[NM]RM[- ]?0*(\d{1,3})\b", text, re.IGNORECASE)
    if match:
        return f"NRM-{int(match.group(1)):03d}"

    lower = text.lower()
    words = re.findall(r"[a-z]+", lower)
    members = _load_members()["members"]

    # 1. Exact full or first-name match.
    for m in members:
        full = m["name"].lower()
        first = full.split()[0]
        if full in lower or (len(first) >= 4 and re.search(rf"\b{re.escape(first)}\b", lower)):
            return m["member_id"]

    # 2. Fuzzy member name match (e.g. "Budi Santos", "Yoga Saptra", "Siti Rahma").
    best_id: str | None = None
    best_score = 0.0
    for m in members:
        parts = m["name"].lower().split()
        first = parts[0]
        full = m["name"].lower()
        # Compare 2-word windows against full name, and single words against first name.
        for i in range(len(words)):
            if len(first) >= 4 and len(words[i]) >= 4:
                r = difflib.SequenceMatcher(None, words[i], first).ratio()
                if r >= 0.80 and words[i][0] == first[0] and r > best_score:
                    best_score = r
                    best_id = m["member_id"]
            if i + 1 < len(words):
                pair = f"{words[i]} {words[i + 1]}"
                r2 = difflib.SequenceMatcher(None, pair, full).ratio()
                if r2 >= 0.78 and r2 > best_score:
                    best_score = r2
                    best_id = m["member_id"]
    if best_id is not None:
        return best_id

    if allow_bare_number:
        bare = re.fullmatch(r"\s*(\d{1,2})\s*", text)
        if bare:
            return f"NRM-{int(bare.group(1)):03d}"
    return None


def _extract_budget(text: str) -> int | None:
    lower = text.lower()
    m_k = re.search(r"\b(\d{1,3})\s*(?:rb|ribu|k)\b", lower)
    if m_k:
        return int(m_k.group(1)) * 1000
    m_num = re.search(r"(?:rp\.?\s*)?(\d{2,3}[.,]\d{3}|\d{4,6})\b", lower)
    if m_num:
        return int(m_num.group(1).replace(".", "").replace(",", ""))
    return None


def _wants_try_new(text: str) -> bool | None:
    lower = text.lower()
    if any(
        k in lower
        for k in ("try new", "new dish", "never ordered", "menu baru", "coba baru", "belum pernah", "anyar", "durung tau", "beda", "different", "explore")
    ):
        return True
    if any(k in lower for k in ("favorit", "favorite", "favourite", "biasanya", "usual", "sering")):
        return False
    return None


def _match_menu_items(text: str, items: list[dict]) -> list[tuple[dict, int]]:
    """Find specific menu dishes mentioned in text, along with requested quantities."""
    lower = text.lower()
    found: list[tuple[dict, int]] = []

    # Sort longest names first so "Nasi Goreng Spesial" matches before shorter substrings.
    sorted_items = sorted(items, key=lambda it: len(it["name"]), reverse=True)
    matched_names: set[str] = set()

    for item in sorted_items:
        name_low = item["name"].lower()
        # Match full name, or distinctive short alias (e.g. "nasi goreng", "soto", "bakso", "gado gado", "kopi", "wedang jahe", "es teh", "es jeruk", "mendoan", "pisang goreng", "bakwan", "kerupuk", "nasi uduk", "mie goreng", "ayam bakar", "ayam goreng").
        aliases = [name_low, name_low.replace("-", " ")]
        words = name_low.replace("-", " ").split()
        if len(words) >= 2:
            aliases.append(" ".join(words[:2]))
        if name_low in ("soto ayam", "bakso sapi", "gado-gado", "tempe mendoan", "bakwan sayur", "kerupuk udang", "kopi tubruk", "wedang jahe"):
            aliases.append(words[0])
            if name_low == "tempe mendoan":
                aliases.append("mendoan")

        pos = -1
        matched_alias = ""
        for alias in aliases:
            m = re.search(rf"\b{re.escape(alias)}\b", lower)
            if m:
                pos = m.start()
                matched_alias = alias
                break

        if pos >= 0 and item["name"] not in matched_names:
            matched_names.add(item["name"])
            qty = 1
            # Check number right before or right after the dish name (e.g., "2 nasi goreng" or "es teh 2" or "es teh loro").
            before = lower[max(0, pos - 14) : pos].strip().split()
            after = lower[pos + len(matched_alias) : pos + len(matched_alias) + 14].strip().split()
            if before:
                tok = before[-1].rstrip("x")
                if tok.isdigit() and 1 <= int(tok) <= 20:
                    qty = int(tok)
                elif tok in QTY_WORDS:
                    qty = QTY_WORDS[tok]
            if qty == 1 and after:
                tok = after[0].rstrip("x,.")
                if tok.isdigit() and 1 <= int(tok) <= 20:
                    qty = int(tok)
                elif tok in QTY_WORDS:
                    qty = QTY_WORDS[tok]
            found.append((item, qty))

    # Fuzzy fallback for heavily misspelled multi-word dish names (e.g. "ayam bakr kecp", "pisang greng kju").
    words = re.findall(r"[a-z]+", lower)
    for item in sorted_items:
        if item["name"] in matched_names:
            continue
        target = item["name"].lower().replace("-", " ")
        t_words = target.split()
        win_sizes = sorted({len(t_words), max(1, len(t_words) - 1)})
        best_ratio = 0.0
        best_pos = -1
        for ws in win_sizes:
            if ws > len(words):
                continue
            for i in range(len(words) - ws + 1):
                window = " ".join(words[i : i + ws])
                if len(window) < 5:
                    continue
                r = difflib.SequenceMatcher(None, window, target).ratio()
                if r >= 0.80 and window[0] == target[0] and r > best_ratio:
                    best_ratio = r
                    best_pos = i
        if best_pos >= 0:
            matched_names.add(item["name"])
            qty = 1
            if best_pos > 0:
                prev = words[best_pos - 1]
                if prev in QTY_WORDS:
                    qty = QTY_WORDS[prev]
            found.append((item, qty))

    return found


def _detect_category_filter(text: str) -> str | None:
    lower = text.lower()
    has_food = any(k in lower for k in ("makanan", "makan", "panganan", "mangan", "main", "meal", "food", "berat", "lauk", "kenyang"))
    has_drink = any(k in lower for k in ("minuman", "minum", "ombenan", "ngombe", "drink", "drinks", "haus", "segar"))
    has_snack = any(k in lower for k in ("camilan", "cemilan", "snack", "snacks", "gorengan", "ngemil", "ringan"))
    hits = [c for c, flag in (("Makanan", has_food), ("Minuman", has_drink), ("Camilan", has_snack)) if flag]
    return hits[0] if len(hits) == 1 else None


def _format_combo_answer(lang: str, res: dict) -> str:
    if "combo" not in res:
        msg = res.get("message", "No recommendation available.")
        if lang == "id":
            return f"Maaf, belum bisa membuat paket: {msg}"
        if lang == "jv":
            return f"Nyuwun pangapunten, dereng saged damel paket: {msg}"
        return msg

    items_lines = []
    for item in res["combo"]:
        tag = ""
        if item["is_new_for_member"]:
            tag = {"id": " (menu baru!)", "jv": " (menu anyar!)", "en": " (new for you!)"}[lang]
        elif item["times_ordered_in_november"] > 0:
            n = item["times_ordered_in_november"]
            tag = {
                "id": f" (favorit, dipesan {n}x)",
                "jv": f" (favorit, tau dipesen {n}x)",
                "en": f" (favorite, ordered {n}x)",
            }[lang]
        items_lines.append(f"  - {item['name']} ({item['category']}) — {item['price']}{tag}")

    coupon = res["coupon_applied"]
    if lang == "jv":
        header = f"Sugeng rawuh, {res['member_name']} ({res['member_id']})! Rekomendasi paket Warung Nirmala kanggo budget {_fmt_rp(res['budget'])}:"
        coupon_line = (
            f"Kupon: {coupon['code']} (-{_fmt_rp(coupon['discount'])}, nganggo {coupon['points_used']} poin)"
            if coupon else "Kupon: durung nganggo kupon"
        )
        footer = (
            f"Subtotal: {_fmt_rp(res['subtotal'])} | {coupon_line}\n"
            f"Total bayar: {_fmt_rp(res['final_price'])} (sisa budget {_fmt_rp(res['remaining_budget'])})\n"
            f"Poin: {res['points_before']} -> {res['points_after']} (+{res['points_earned']} poin anyar)"
        )
        follow = "Pengen langsung pesen paket iki, ganti budget, utowo njajal menu anyar?"
    elif lang == "en":
        header = f"Welcome to Warung Nirmala, {res['member_name']} ({res['member_id']})! Here is your combo within {_fmt_rp(res['budget'])}:"
        coupon_line = (
            f"Coupon: {coupon['code']} (-{_fmt_rp(coupon['discount'])}, {coupon['points_used']} pts)"
            if coupon else "Coupon: none applied"
        )
        footer = (
            f"Subtotal: {_fmt_rp(res['subtotal'])} | {coupon_line}\n"
            f"Final price: {_fmt_rp(res['final_price'])} (remaining budget {_fmt_rp(res['remaining_budget'])})\n"
            f"Points: {res['points_before']} -> {res['points_after']} (+{res['points_earned']} earned)"
        )
        follow = "Would you like to order this combo, adjust your budget, or try dishes you haven't ordered yet?"
    else:
        header = f"Halo {res['member_name']} ({res['member_id']})! Ini rekomendasi paket Warung Nirmala sesuai budget {_fmt_rp(res['budget'])}:"
        coupon_line = (
            f"Kupon: {coupon['code']} (-{_fmt_rp(coupon['discount'])}, pakai {coupon['points_used']} poin)"
            if coupon else "Kupon: tidak ada kupon dipakai"
        )
        footer = (
            f"Subtotal: {_fmt_rp(res['subtotal'])} | {coupon_line}\n"
            f"Total bayar: {_fmt_rp(res['final_price'])} (sisa budget {_fmt_rp(res['remaining_budget'])})\n"
            f"Poin: {res['points_before']} -> {res['points_after']} (+{res['points_earned']} poin baru)"
        )
        follow = "Mau langsung pesan paket ini, ubah budget, atau coba menu baru yang belum pernah dipesan?"
    return "\n".join([header, *items_lines, footer, "", follow])


@dataclass
class AgentState:
    """Conversational memory and live Warung order cart."""

    language: str = "id"
    member_id: str | None = None
    budget: int = 35000
    try_new: bool = False
    awaiting: str | None = None  # "member_id"
    cart: dict[str, dict] = field(default_factory=dict)  # dish_name -> {item, qty}
    last_recommended_combo: list[dict] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)

    def reset(self) -> None:
        self.language = "id"
        self.member_id = None
        self.budget = 35000
        self.try_new = False
        self.awaiting = None
        self.cart.clear()
        self.last_recommended_combo.clear()
        self.history.clear()


class WarungLocalAgent:
    """Stateful ReAct Warung agent: reasons over tools, prices, orders, members, and language."""

    def __init__(self) -> None:
        self.state = AgentState()

    def _add_to_cart(self, item: dict, qty: int) -> None:
        name = item["name"]
        if name in self.state.cart:
            self.state.cart[name]["qty"] += qty
        else:
            self.state.cart[name] = {"item": item, "qty": qty}

    def _cart_summary(self, lang: str, is_checkout: bool = False) -> str:
        if not self.state.cart:
            return {
                "id": "Keranjang pesanan Anda masih kosong. Mau pesan menu apa hari ini?",
                "jv": "Pesanan sampeyan taksih kosong. Badhe tumbas menu nopo dino iki?",
                "en": "Your order cart is currently empty. What would you like to order today?",
            }[lang]

        subtotal = 0
        lines = []
        for entry in self.state.cart.values():
            it = entry["item"]
            qty = entry["qty"]
            price_int = _parse_price(it["price"])
            line_total = price_int * qty
            subtotal += line_total
            lines.append(f"  - {it['name']} x{qty} ({it['price']}) = {_fmt_rp(line_total)}")

        coupon_text = ""
        final_total = subtotal
        points_line = ""
        if self.state.member_id:
            data = _load_members()
            member = _find_member(data, self.state.member_id)
            if member:
                pts = member["points_balance"]
                coupon = _best_coupon_for(data["program"]["coupons"], pts, subtotal)
                if coupon:
                    final_total = subtotal - coupon["discount"]
                    earned = final_total // 1000
                    pts_after = pts - coupon["points"] + earned
                    coupon_text = {
                        "id": f"Kupon member {member['name']} ({member['member_id']}): {coupon['code']} (-{_fmt_rp(coupon['discount'])}, pakai {coupon['points']} poin)",
                        "jv": f"Kupon member {member['name']} ({member['member_id']}): {coupon['code']} (-{_fmt_rp(coupon['discount'])}, nganggo {coupon['points']} poin)",
                        "en": f"Member coupon for {member['name']} ({member['member_id']}): {coupon['code']} (-{_fmt_rp(coupon['discount'])}, {coupon['points']} pts)",
                    }[lang]
                    points_line = {
                        "id": f"Poin: {pts} -> {pts_after} (+{earned} poin baru)",
                        "jv": f"Poin: {pts} -> {pts_after} (+{earned} poin anyar)",
                        "en": f"Points: {pts} -> {pts_after} (+{earned} earned)",
                    }[lang]
                else:
                    earned = subtotal // 1000
                    points_line = {
                        "id": f"Member {member['name']} ({pts} poin) — dapat +{earned} poin dari pesanan ini",
                        "jv": f"Member {member['name']} ({pts} poin) — pikantuk +{earned} poin saking pesanan iki",
                        "en": f"Member {member['name']} ({pts} pts) — earns +{earned} pts from this order",
                    }[lang]

        if is_checkout:
            title = {
                "id": "=== STRUK PESANAN WARUNG NIRMALA ===",
                "jv": "=== STRUK PESANAN WARUNG NIRMALA ===",
                "en": "=== WARUNG NIRMALA ORDER RECEIPT ===",
            }[lang]
            closing = {
                "id": "Pesanan sedang disiapkan! Terima kasih sudah jajan di Warung Nirmala.",
                "jv": "Pesanan nembe dipun siapkan! Matur nuwun sampun tumbas wonten Warung Nirmala.",
                "en": "Your order is being prepared! Thank you for dining at Warung Nirmala.",
            }[lang]
        else:
            title = {
                "id": "Pesanan Anda saat ini:",
                "jv": "Pesanan sampeyan sakniki:",
                "en": "Your current order:",
            }[lang]
            if self.state.member_id:
                closing = {
                    "id": "Mau tambah minum/camilan lagi, atau ketik 'bayar' untuk menyelesaikan pesanan?",
                    "jv": "Badhe tambah ombenan/camilan malih, utowo ketik 'bayar' kanggo ngrampungke pesanan?",
                    "en": "Would you like to add a drink/snack, or say 'checkout' to finish your order?",
                }[lang]
            else:
                closing = {
                    "id": "Mau tambah minum/camilan, sebutkan ID member (mis. NRM-001) biar dapat diskon poin, atau ketik 'bayar' untuk checkout?",
                    "jv": "Badhe tambah ombenan/camilan, sebutke ID member (contone NRM-001) ben entuk diskon poin, utowo ketik 'bayar'?",
                    "en": "Want to add a drink/snack, share your member ID (e.g. NRM-001) for a points discount, or say 'checkout'?",
                }[lang]

        out_lines = [title, *lines, f"Subtotal: {_fmt_rp(subtotal)}"]
        if coupon_text:
            out_lines.append(coupon_text)
        total_label = {"id": "Total bayar", "jv": "Total bayar", "en": "Total to pay"}[lang]
        out_lines.append(f"{total_label}: {_fmt_rp(final_total)}")
        if points_line:
            out_lines.append(points_line)
        out_lines.extend(["", closing])
        return "\n".join(out_lines)

    def handle_turn(self, raw_text: str) -> dict:
        text, corrections = normalize_user_text(raw_text)
        lang = detect_language(f"{raw_text} {text}", default=self.state.language)
        self.state.language = lang
        lower = text.lower().strip()

        tool_calls: list[dict] = []
        thoughts: list[str] = []
        answers: list[str] = []

        if corrections:
            shown = ", ".join(f"'{a}' -> '{b}'" for a, b in corrections[:5])
            thoughts.append(f"Understood typo/pronunciation: {shown}.")

        # Extract slots.
        found_id = _extract_member_id(text, allow_bare_number=(self.state.awaiting == "member_id"))
        found_budget = _extract_budget(text)
        found_try_new = _wants_try_new(text)

        if found_id:
            self.state.member_id = found_id
        if found_budget is not None:
            self.state.budget = found_budget
        if found_try_new is not None:
            self.state.try_new = found_try_new

        # Inspect menu once when reasoning needs menu items (recorded as list_food tool call when used).
        all_menu: list[dict] | None = None

        def get_menu() -> list[dict]:
            nonlocal all_menu
            if all_menu is None:
                res = list_food()
                tool_calls.append({"name": "list_food", "args": {}})
                all_menu = res["items"]
            return all_menu

        # Pre-check menu dish names cleanly (without recording list_food unless actually used).
        cached_items = list_food()["items"]
        mentioned_dishes = _match_menu_items(text, cached_items)

        # Intent classification (agentic reasoning).
        wants_date = any(k in lower for k in ("tanggal", "date", "day is it", "hari ini", "dino iki", "what day"))
        wants_cheap = any(k in lower for k in ("murah", "termurah", "cheap", "cheapest", "affordable", "terjangkau", "irit"))
        wants_expensive = any(k in lower for k in ("mahal", "termahal", "expensive", "priciest", "premium", "paling enak"))
        wants_under_price = found_budget is not None and any(k in lower for k in ("di bawah", "dibawah", "under", "kurang dari", "maksimal", "max", "budget"))
        wants_full_menu = any(
            k in lower
            for k in ("all menu", "full menu", "daftar menu", "semua menu", "menu apa", "menu opo", "what food", "what do you have", "list menu", "menu lengkap")
        )
        wants_order_combo = bool(self.state.last_recommended_combo) and any(
            k in lower for k in ("paket itu", "paket ini", "paket iki", "pesen paket", "pesan paket", "order that", "order this", "ambil paket", "jadi pesan", "jadi pesen")
        )
        wants_buy = any(k in lower for k in ("beli", "tumbas", "pesan", "pesen", "order", "tambah", "add", "ambil", "jadinya"))
        wants_remove = any(k in lower for k in ("hapus", "batal", "cancel", "remove", "kurangi", "kosongkan", "clear"))
        wants_checkout = any(k in lower for k in ("checkout", "bayar", "mbayar", "struk", "bill", "receipt", "total bayar", "selesai", "udah itu aja", "sampun"))
        wants_cart = any(k in lower for k in ("keranjang", "cart", "pesanan saya", "pesanan ku", "pesananku", "my order"))
        wants_price_info = any(k in lower for k in ("berapa", "piro", "pira", "pinten", "harga", "regane", "how much", "price", "cost", "apa itu", "deskripsi"))
        explicit_combo_ask = any(
            k in lower for k in ("combo", "paket", "hemat", "duwit", "rekomendasi", "recommend", "suggest")
        ) or (found_budget is not None and not wants_under_price) or (found_try_new is not None)
        wants_member_combo = (
            self.state.awaiting == "member_id"
            or explicit_combo_ask
            or (
                not self.state.cart
                and (
                    found_id is not None
                    or any(k in lower for k in ("poin", "point", "kupon", "coupon", "member"))
                )
            )
        )
        if wants_order_combo:
            wants_member_combo = False

        # 1. Date tool.
        if wants_date:
            thoughts.append("User asked for the current date -> calling get_current_date.")
            res = get_current_date()
            tool_calls.append({"name": "get_current_date", "args": {}})
            answers.append(
                {
                    "id": f"Hari ini tanggal {res['date']} ({res['weekday']}).",
                    "jv": f"Dino iki tanggal {res['date']} ({res['weekday']}).",
                    "en": f"Today is {res['weekday']}, {res['date']}.",
                }[lang]
            )

        # 2. Remove / clear cart.
        if wants_remove:
            if mentioned_dishes:
                removed = []
                for it, _ in mentioned_dishes:
                    if self.state.cart.pop(it["name"], None):
                        removed.append(it["name"])
                thoughts.append(f"User removed items from order cart: {removed}.")
                if removed:
                    prefix = {
                        "id": f"Oke, {', '.join(removed)} sudah dihapus dari pesanan.",
                        "jv": f"Nggih, {', '.join(removed)} sampun dipun hapus saking pesanan.",
                        "en": f"Removed {', '.join(removed)} from your order.",
                    }[lang]
                    answers.append(prefix + "\n\n" + self._cart_summary(lang))
                else:
                    answers.append(
                        {
                            "id": "Menu tersebut belum ada di pesanan Anda.",
                            "jv": "Menu punika dereng wonten ing pesanan sampeyan.",
                            "en": "That item is not in your current order.",
                        }[lang]
                    )
            else:
                thoughts.append("User canceled/cleared current order cart.")
                self.state.cart.clear()
                answers.append(
                    {
                        "id": "Baik, semua pesanan di keranjang sudah dibatalkan. Mau mulai pesan lagi?",
                        "jv": "Nggih, sedaya pesanan sampun dibatalke. Badhe mulai pesen malih?",
                        "en": "Okay, your order cart has been cleared. Ready to start a fresh order?",
                    }[lang]
                )

        # 3. Order the last recommended combo directly into cart!
        elif wants_order_combo:
            thoughts.append("User confirmed ordering the last recommended combo -> adding combo items to cart.")
            for combo_it in self.state.last_recommended_combo:
                full_it = next((m for m in cached_items if m["name"] == combo_it["name"]), None)
                if full_it:
                    self._add_to_cart(full_it, 1)
            answers.append(self._cart_summary(lang))

        # 4. Buying / ordering specific dishes (e.g. "kulo tumbas nasi goreng spesial", "tambah es teh 2")!
        elif mentioned_dishes and (wants_buy or not wants_price_info):
            get_menu()  # Ground dish prices via list_food tool.
            ordered_desc = ", ".join(f"{it['name']} x{qty}" for it, qty in mentioned_dishes)
            thoughts.append(
                f"User wants to order specific menu item(s): {ordered_desc} -> verifying prices with list_food and adding to cart."
            )
            for it, qty in mentioned_dishes:
                self._add_to_cart(it, qty)
            added_msg = {
                "id": f"Siap! Sudah saya masukkan ke pesanan: {ordered_desc}.",
                "jv": f"Nggih, siap! Sampun kulo cathet ing pesanan: {ordered_desc}.",
                "en": f"Got it! Added to your order: {ordered_desc}.",
            }[lang]
            answers.append(added_msg + "\n\n" + self._cart_summary(lang))

        # 5. Asking price / details of specific dishes (e.g. "harga nasi goreng berapa?").
        elif mentioned_dishes and wants_price_info:
            thoughts.append("User asked about specific dish price/details -> looking up via search_menu.")
            lines = []
            for it, _ in mentioned_dishes:
                res = search_menu(query=it["name"])
                tool_calls.append({"name": "search_menu", "args": {"query": it["name"]}})
                desc = next((m["description"] for m in res["matches"] if m["name"] == it["name"]), "")
                lines.append(f"  - {it['name']} ({it['category']}) — {it['price']}" + (f"\n    {desc}" if desc else ""))
            prompt = {
                "id": "Mau langsung saya masukkan ke pesanan?",
                "jv": "Badhe langsung kulo cathet ing pesanan?",
                "en": "Would you like me to add any of these to your order?",
            }[lang]
            answers.append("\n".join(lines) + "\n\n" + prompt)

        # 6. Checkout / viewing cart / applying member ID to active cart.
        elif wants_checkout or wants_cart or (found_id and self.state.cart and not wants_member_combo):
            if wants_checkout:
                thoughts.append("User requested checkout -> finalizing order receipt with member coupon if available.")
                answers.append(self._cart_summary(lang, is_checkout=True))
                self.state.cart.clear()
            else:
                thoughts.append("User checked cart or provided member ID for current order -> recalculating totals & coupon.")
                answers.append(self._cart_summary(lang))

        # 7. Price & category reasoning ("makanan murah yang mana?", "minuman termurah", "menu di bawah 20rb")!
        elif (wants_cheap or wants_expensive or (wants_under_price and not wants_member_combo)) and not wants_full_menu:
            items = get_menu()
            cat = _detect_category_filter(text)
            pool = [i for i in items if (cat is None or i["category"] == cat)]
            pool_priced = [(i, _parse_price(i["price"])) for i in pool]

            if wants_under_price and found_budget is not None and not wants_cheap and not wants_expensive:
                filtered = sorted([(i, p) for i, p in pool_priced if p <= found_budget], key=lambda x: x[1])
                thoughts.append(
                    f"User wants {cat or 'menu'} items under {_fmt_rp(found_budget)} -> called list_food and filtered {len(filtered)} matches."
                )
                if filtered:
                    lines = [f"  - {i['name']} ({i['category']}) — {i['price']}" for i, _ in filtered]
                    intro = {
                        "id": f"Menu {cat or 'Warung Nirmala'} dengan harga sampai {_fmt_rp(found_budget)}:",
                        "jv": f"Menu {cat or 'Warung Nirmala'} sing regane maksimal {_fmt_rp(found_budget)}:",
                        "en": f"{cat or 'Warung Nirmala'} items priced up to {_fmt_rp(found_budget)}:",
                    }[lang]
                    follow = {
                        "id": "Mau pesan salah satunya, atau mau saya rakitkan paket hemat pakai poin member?",
                        "jv": "Badhe tumbas salah satunggal, utowo kulo pilihkan paket hemat nganggo poin member?",
                        "en": "Would you like to order one of these, or build a budget combo with member points?",
                    }[lang]
                    answers.append("\n".join([intro, *lines, "", follow]))
                else:
                    min_item, min_p = min(pool_priced, key=lambda x: x[1])
                    answers.append(
                        {
                            "id": f"Belum ada menu di bawah {_fmt_rp(found_budget)}. Yang paling murah adalah {min_item['name']} ({min_item['price']}). Kalau punya poin member, bisa dapat diskon hingga Rp 20.000!",
                            "jv": f"Dereng wonten menu ing ngandhap {_fmt_rp(found_budget)}. Sing paling murah yaiku {min_item['name']} ({min_item['price']}). Yen gadah poin member, saged entuk diskon ngantos Rp 20.000!",
                            "en": f"No dish is under {_fmt_rp(found_budget)}. The cheapest option is {min_item['name']} ({min_item['price']}), or use member points for up to Rp 20.000 off!",
                        }[lang]
                    )
            else:
                reverse = wants_expensive and not wants_cheap
                ranked = sorted(pool_priced, key=lambda x: x[1], reverse=reverse)
                top_n = ranked[:4] if cat else ranked[:5]
                direction = "most expensive" if reverse else "cheapest"
                thoughts.append(
                    f"User asked for the {direction} {cat or 'menu'} options -> called list_food and ranked prices."
                )
                lines = [f"  {idx}. {i['name']} ({i['category']}) — {i['price']}" for idx, (i, _) in enumerate(top_n, 1)]
                if reverse:
                    intro = {
                        "id": f"Ini pilihan {cat or 'menu'} paling spesial / premium di Warung Nirmala:",
                        "jv": f"Iki pilihan {cat or 'menu'} paling spesial ing Warung Nirmala:",
                        "en": f"Here are the top premium {cat or 'menu'} dishes at Warung Nirmala:",
                    }[lang]
                else:
                    intro = {
                        "id": f"Halo! Untuk {cat.lower() if cat else 'menu'} yang paling murah di Warung Nirmala:",
                        "jv": f"Sugeng rawuh! Kanggo {cat.lower() if cat else 'menu'} sing paling murah ing Warung Nirmala:",
                        "en": f"Here are the most affordable {cat or 'menu'} options at Warung Nirmala:",
                    }[lang]
                follow = {
                    "id": "Mau langsung pesan salah satunya, atau punya ID member biar makin hemat pakai poin?",
                    "jv": "Badhe langsung tumbas salah satunggal, utowo gadah ID member ben tambah hemat nganggo poin?",
                    "en": "Would you like to order one of these, or share your member ID to save even more with points?",
                }[lang]
                answers.append("\n".join([intro, *lines, "", follow]))

        # 8. Full menu or single-category browse ("daftar menu opo wae?", "ada minuman apa?").
        elif wants_full_menu or (_detect_category_filter(text) and any(k in lower for k in ("ada", "apa", "opo", "list", "show", "lihat", "punya")) and not wants_member_combo):
            items = get_menu()
            cat = None if wants_full_menu else _detect_category_filter(text)
            shown = [i for i in items if (cat is None or i["category"] == cat)]
            thoughts.append(f"User wants to browse {'all menu items' if cat is None else cat} -> calling list_food.")
            lines = [f"  - {i['name']} ({i['category']}) — {i['price']}" for i in shown]
            label = cat or ("menu lengkap" if lang != "en" else "full menu")
            intro = {
                "id": f"Daftar {label} Warung Nirmala ({len(shown)} pilihan):",
                "jv": f"Daftar {label} Warung Nirmala ({len(shown)} pilihan):",
                "en": f"Warung Nirmala {label} ({len(shown)} items):",
            }[lang]
            follow = {
                "id": "Mau pesan menu yang mana? Atau sebutkan ID member + budget untuk rekomendasi paket hemat!",
                "jv": "Badhe tumbas menu sing pundi? Utowo sebutke ID member + budget kanggo rekomendasi paket hemat!",
                "en": "Which dish would you like to order? Or share your member ID + budget for a combo recommendation!",
            }[lang]
            answers.append("\n".join([intro, *lines, "", follow]))

        # 9. Member personalized combo tool (`recommend_member_combo`).
        elif wants_member_combo:
            if self.state.member_id is None:
                self.state.awaiting = "member_id"
                thoughts.append("Need member_id before calling recommend_member_combo -> asking user.")
                answers.append(
                    {
                        "id": f"Siap! Untuk budget {_fmt_rp(self.state.budget)}, boleh sebutkan ID member Nirmala Anda (misalnya NRM-001) atau nama member Anda?",
                        "jv": f"Siap! Kanggo budget {_fmt_rp(self.state.budget)}, nyuwun tulung sebutke ID member Nirmala sampeyan (contone NRM-001) utowo asma sampeyan?",
                        "en": f"Sure! For a {_fmt_rp(self.state.budget)} budget, could you share your Nirmala Member ID (e.g. NRM-001) or member name?",
                    }[lang]
                )
            else:
                self.state.awaiting = None
                args = {
                    "member_id": self.state.member_id,
                    "budget": self.state.budget,
                    "try_new": self.state.try_new,
                }
                thoughts.append(
                    f"Reasoning: member={self.state.member_id}, budget={self.state.budget}, try_new={self.state.try_new} -> calling recommend_member_combo."
                )
                res = recommend_member_combo(**args)
                tool_calls.append({"name": "recommend_member_combo", "args": args})
                if "combo" in res:
                    self.state.last_recommended_combo = res["combo"]
                answers.append(_format_combo_answer(lang, res))

        # 10. Conversational small-talk & semantic menu search (never call search_menu on greetings!).
        if not answers:
            clean_words = re.findall(r"[a-z]+", lower)
            greeting_words = {
                "halo", "hallo", "hai", "hei", "hey", "hello", "hi", "permisi", "punten",
                "kulonuwun", "pagi", "siang", "sore", "malam", "selamat", "sugeng",
                "enjang", "sonten", "dalu", "rawuh", "assalamualaikum", "salam", "p",
            }
            filler_words = {
                "mbak", "mas", "bu", "ibu", "pak", "bapak", "kak", "kakak", "bro", "sis",
                "min", "admin", "warung", "nirmala", "ya", "yah", "dong", "nih", "nya",
                "there", "here", "apa", "kabar", "kabare", "piye", "how", "are", "you",
                "kulo", "nuwun", "juga", "semua", "bisa", "bantu", "tolong",
            }
            is_greeting = bool(clean_words) and bool(set(clean_words) & greeting_words) and set(clean_words).issubset(greeting_words | filler_words)
            is_thanks = any(k in lower for k in ("terima kasih", "makasih", "matur nuwun", "thank you", "thanks"))
            is_identity = any(
                k in lower
                for k in ("siapa kamu", "kamu siapa", "kamu bisa apa", "bisa apa aja", "bisa ngapain", "who are you", "what can you do", "help", "bantuan", "kowe sopo", "iso opo")
            )
            is_yes = bool(re.fullmatch(r"(ya|iya|iyaa|yap|yup|oke|ok|okey|siap|boleh|mau|gas|lanjut|yes|sure|nggih|iyo|monggo)[!.,\s]*", lower))
            is_no = bool(re.fullmatch(r"(tidak|enggak|nggak|gak|ga|ndak|ora|mboten|no|nope|cukup|sudah|udah)[!.,\s]*", lower))

            if is_greeting:
                thoughts.append("User greeted the warung -> replying warmly without calling a tool.")
                answers.append(
                    {
                        "id": "Halo juga! Selamat datang di Warung Nirmala. Ada yang bisa saya bantu? Mau lihat menu, cari makanan murah/pedas, langsung pesan, atau cek paket hemat pakai poin member?",
                        "jv": "Sugeng rawuh ing Warung Nirmala! Wonten ingkang saged kulo bantu? Badhe ndelok menu, golek panganan murah/pedes, langsung tumbas, utowo nyuwun rekomendasi paket hemat nganggo poin member?",
                        "en": "Hello! Welcome to Warung Nirmala. How can I help you today — browse the menu, find affordable or spicy dishes, place an order, or build a member points combo?",
                    }[lang]
                )
            elif is_thanks:
                thoughts.append("User expressed thanks -> replying politely.")
                answers.append(
                    {
                        "id": "Sama-sama! Selamat menikmati hidangan Warung Nirmala. Bilang saja kalau mau pesan atau tanya menu lain ya!",
                        "jv": "Sami-sami! Monggo dipun nikmati hidangan Warung Nirmala. Kabari mawon yen badhe tumbas utowo takon menu liyane nggih!",
                        "en": "You're very welcome! Enjoy your meal at Warung Nirmala. Let me know anytime if you need anything else!",
                    }[lang]
                )
            elif is_identity:
                thoughts.append("User asked about capabilities -> explaining Warung Nirmala AI features.")
                answers.append(
                    {
                        "id": "Saya asisten AI Warung Nirmala! Saya bisa bantu:\n  1. Cek daftar menu & cari makanan sesuai selera (pedas, manis, hangat, murah, dll.)\n  2. Catat pesanan ke keranjang, hitung total, dan cetak struk ('bayar')\n  3. Rekomendasikan paket hemat khusus Nirmala Member sesuai budget & poin Anda (pakai tool recommend_member_combo)\n  4. Deteksi bahasa otomatis (Bahasa Indonesia, Basa Jawa, English).",
                        "jv": "Kulo asisten AI Warung Nirmala! Kulo saged bantu:\n  1. Ndelok daftar menu lan golek panganan (pedes, legi, anget, murah, lsp.)\n  2. Nyathet pesanan, ngitung total + diskon poin member, lan nyetak struk ('bayar')\n  3. Milihke paket hemat Nirmala Member miturut budget lan poin sampeyan\n  4. Otomatis mangsuli nganggo basa sampeyan (Basa Jawa, Indonesia, English).",
                        "en": "I'm the Warung Nirmala AI assistant! I can:\n  1. Show the menu & search dishes by craving or price (cheap, spicy, sweet, under Rp 20k)\n  2. Take your order into a cart, apply Nirmala Member point coupons, and generate a receipt\n  3. Recommend a personalized member combo within your budget (using recommend_member_combo)\n  4. Reply automatically in your language (English, Bahasa Indonesia, Basa Jawa).",
                    }[lang]
                )
            elif is_yes:
                thoughts.append("User confirmed positively -> continuing current conversation context.")
                if self.state.last_recommended_combo and not self.state.cart:
                    for combo_it in self.state.last_recommended_combo:
                        full_it = next((m for m in cached_items if m["name"] == combo_it["name"]), None)
                        if full_it:
                            self._add_to_cart(full_it, 1)
                    answers.append(self._cart_summary(lang))
                elif self.state.cart:
                    answers.append(self._cart_summary(lang))
                else:
                    answers.append(
                        {
                            "id": "Siap! Mau langsung sebutkan nama menunya, lihat daftar menu, atau sebutkan ID member + budget Anda?",
                            "jv": "Nggih, siap! Badhe langsung sebutke jeneng menune, ndelok daftar menu, utowo sebutke ID member + budget sampeyan?",
                            "en": "Great! Tell me which dish you'd like, ask for the menu, or share your member ID and budget!",
                        }[lang]
                    )
            elif is_no:
                thoughts.append("User declined / said enough -> checking if cart is ready for checkout.")
                if self.state.cart:
                    answers.append(
                        {
                            "id": "Baik! Kalau pesanannya sudah cukup, ketik 'bayar' untuk cetak struk ya.",
                            "jv": "Nggih! Yen pesanane sampun cekap, ketik 'bayar' kanggo nyetak struk nggih.",
                            "en": "Okay! Whenever your order is ready, just type 'checkout' for your receipt.",
                        }[lang]
                    )
                else:
                    answers.append(
                        {
                            "id": "Baik, santai saja! Kabari ya kalau nanti mau lihat menu atau pesan makan di Warung Nirmala.",
                            "jv": "Nggih, santai mawon! Kabari nggih yen mengko badhe ndelok menu utowo tumbas ing Warung Nirmala.",
                            "en": "No problem! Just let me know whenever you'd like to check the menu or order.",
                        }[lang]
                    )
            else:
                # Reason with RAG only when query has meaningful matches; otherwise guide naturally.
                translated = [CRAVING_MAP.get(t, t) for t in clean_words]
                query = " ".join(translated)
                res = search_menu(query=query)
                if res["matches"]:
                    tool_calls.append({"name": "search_menu", "args": {"query": query}})
                    thoughts.append(f"Matched food preference via search_menu(query='{query}').")
                    lines = [f"  - {m['name']} — {m['price']} ({m['description']})" for m in res["matches"]]
                    intro = {
                        "id": "Menu Warung Nirmala yang paling cocok dengan yang Anda cari:",
                        "jv": "Menu Warung Nirmala sing paling cocok karo sing sampeyan goleki:",
                        "en": "Here are the closest matching dishes at Warung Nirmala:",
                    }[lang]
                    follow = {
                        "id": "Mau langsung pesan salah satunya? Ketik saja nama menunya!",
                        "jv": "Badhe langsung tumbas salah satunggal? Ketik mawon jeneng menune!",
                        "en": "Would you like to order any of these? Just tell me the dish name!",
                    }[lang]
                    answers.append("\n".join([intro, *lines, "", follow]))
                else:
                    thoughts.append("Conversational message with no direct menu match -> responding naturally in character.")
                    answers.append(
                        {
                            "id": "Siap, ada yang ingin dipesan atau ditanyakan di Warung Nirmala? Bilang saja mau makan apa, minum apa, atau budget Anda berapa ya!",
                            "jv": "Nggih, wonten sing badhe dipun tumbas utowo ditakonke ing Warung Nirmala? Matur mawon badhe dhahar nopo, ngunjuk nopo, utowo budget pinten nggih!",
                            "en": "Sure thing! Just let me know what you'd like to eat, drink, or what budget you have in mind at Warung Nirmala.",
                        }[lang]
                    )

        final_answer = "\n\n".join(answers)
        self.state.history.append({"user": text, "language": lang, "tool_calls": tool_calls, "answer": final_answer})
        return {
            "language": lang,
            "language_name": _lang_name(lang),
            "thoughts": thoughts,
            "tool_calls": tool_calls,
            "answer": final_answer,
        }


async def _ask_live_strands(agent, question: str) -> tuple[list[dict], str]:
    """Run one turn on the real Strands Agent and return ONLY new tool calls + answer."""
    prev_len = len(agent.messages)
    result = await agent.invoke_async(question)
    new_calls: list[dict] = []
    for msg in agent.messages[prev_len:]:
        for block in msg.get("content", []):
            if "toolUse" in block:
                call = block["toolUse"]
                new_calls.append({"name": call["name"], "args": call["input"]})
    return new_calls, str(result).strip()


def _cart_hud_label(agent: WarungLocalAgent) -> str:
    if not agent.state.cart:
        return "Empty (0 items)"
    qty_total = sum(e["qty"] for e in agent.state.cart.values())
    sub = sum(_parse_price(e["item"]["price"]) * e["qty"] for e in agent.state.cart.values())
    return f"{qty_total} item(s) • {_fmt_rp(sub)}"


def _member_hud_label(agent: WarungLocalAgent) -> str:
    if not agent.state.member_id:
        return "Guest"
    m = _find_member(_load_members(), agent.state.member_id)
    if not m:
        return agent.state.member_id
    return f"{m['member_id']} ({m['points_balance']} pts)"


def _print_hud(frame: int, mode_short: str, agent: WarungLocalAgent, theme: str, celebrate: bool = False) -> None:
    cart_qty = sum(e["qty"] for e in agent.state.cart.values())
    print(tui.render_town_frame(frame, theme=theme, cart_count=cart_qty, celebrate=celebrate))
    print(
        tui.render_status_bar(
            mode_label=mode_short,
            lang_label=_lang_name(agent.state.language),
            member_label=_member_hud_label(agent),
            budget_label=_fmt_rp(agent.state.budget),
            cart_label=_cart_hud_label(agent),
        )
    )


def interactive_chat(prefer_live: bool = False, animate: bool = True) -> int:
    load_env()
    local_agent = WarungLocalAgent()
    live_agent = None
    theme = "evening"
    frame = 0

    if prefer_live:
        try:
            from agent.agent import build_agent

            live_agent = build_agent()
        except Exception as exc:
            print(f"[Live LLM unavailable at startup: {exc}. Using local ReAct mode.]\n")
            prefer_live = False

    mode_short = "Live Strands" if prefer_live else "ReAct AI"

    if animate and tui.is_interactive_tty():
        frame = tui.play_town_animation(frames=10, delay=0.11, theme=theme, cart_count=0, clear_screen=True)
    else:
        print(tui.render_town_frame(frame, theme=theme, cart_count=0))

    print(
        tui.render_status_bar(
            mode_label=mode_short,
            lang_label=_lang_name(local_agent.state.language),
            member_label=_member_hud_label(local_agent),
            budget_label=_fmt_rp(local_agent.state.budget),
            cart_label=_cart_hud_label(local_agent),
        )
    )
    print(
        tui.render_agent_card(
            language_name="ID / JV / EN",
            thoughts=[],
            tool_calls=[],
            answer="Halo / Sugeng rawuh / Welcome to Warung Nirmala!\nMau lihat menu, cari makanan murah/pedas, langsung pesan, atau pakai poin member hari ini?",
        )
    )
    print()

    while True:
        try:
            prompt_str = f"{tui.gold(tui.bold('You'))} {tui.amber('>')} "
            user_input = input(prompt_str).strip()
        except (EOFError, KeyboardInterrupt):
            print(
                "\n"
                + tui.render_agent_card(
                    language_name=_lang_name(local_agent.state.language),
                    thoughts=[],
                    tool_calls=[],
                    answer="Matur nuwun / Terima kasih sudah mampir ke Warung Nirmala! Sampai jumpa lagi.",
                )
            )
            return 0

        if not user_input:
            continue

        cmd = user_input.lower()
        if cmd in ("/quit", "/exit", "quit", "exit", "keluar"):
            print(
                tui.render_agent_card(
                    language_name=_lang_name(local_agent.state.language),
                    thoughts=[],
                    tool_calls=[],
                    answer="Terima kasih sudah mampir ke Warung Nirmala! Sampai jumpa lagi.",
                )
            )
            return 0
        if cmd == "/reset":
            local_agent.state.reset()
            if live_agent is not None:
                from agent.agent import build_agent

                live_agent = build_agent()
            frame += 1
            print(tui.emerald("  [Conversation memory & cart cleared.]\n"))
            continue
        if cmd == "/town":
            cart_qty = sum(e["qty"] for e in local_agent.state.cart.values())
            frames_run = tui.play_town_animation(
                frames=24, delay=0.11, theme=theme, cart_count=cart_qty, clear_screen=True
            )
            frame += frames_run
            print(
                tui.render_status_bar(
                    mode_label=mode_short,
                    lang_label=_lang_name(local_agent.state.language),
                    member_label=_member_hud_label(local_agent),
                    budget_label=_fmt_rp(local_agent.state.budget),
                    cart_label=_cart_hud_label(local_agent),
                )
            )
            print()
            continue
        if cmd == "/theme":
            theme = "day" if theme == "evening" else "evening"
            frame += 1
            _print_hud(frame, mode_short, local_agent, theme)
            print()
            continue
        if cmd == "/members":
            print("\n" + tui.render_members_table(_load_members()["members"]) + "\n")
            continue
        if cmd == "/cart":
            print(
                "\n"
                + tui.render_agent_card(
                    language_name=_lang_name(local_agent.state.language),
                    thoughts=[],
                    tool_calls=[],
                    answer=local_agent._cart_summary(local_agent.state.language),
                )
                + "\n"
            )
            continue
        if cmd == "/menu":
            out = local_agent.handle_turn("daftar menu lengkap")
            print(
                "\n"
                + tui.render_agent_card(
                    language_name=out["language_name"],
                    thoughts=out["thoughts"],
                    tool_calls=out["tool_calls"],
                    answer=out["answer"],
                )
                + "\n"
            )
            continue
        if cmd == "/demo":
            print()
            run_demo()
            print()
            continue
        if cmd == "/mode":
            if prefer_live:
                prefer_live = False
                mode_short = "ReAct AI"
                print(tui.cyan("  [Switched to LOCAL ReAct agentic mode (zero API credits).]\n"))
            else:
                try:
                    from agent.agent import build_agent

                    live_agent = build_agent()
                    prefer_live = True
                    mode_short = "Live Strands"
                    print(tui.cyan("  [Switched to LIVE Strands LLM mode.]\n"))
                except Exception as exc:
                    print(tui.coral(f"  [Cannot switch to live mode: {exc}]\n"))
            continue

        if animate:
            tui.play_thinking_spinner()

        if prefer_live and live_agent is not None:
            try:
                tool_calls, answer = asyncio.run(_ask_live_strands(live_agent, user_input))
                lang = detect_language(user_input, default=local_agent.state.language)
                local_agent.state.language = lang
                frame += 1
                print(
                    "\n"
                    + tui.render_agent_card(
                        language_name=f"Live Strands • {_lang_name(lang)}",
                        thoughts=[],
                        tool_calls=tool_calls,
                        answer=answer,
                    )
                    + "\n"
                )
                continue
            except Exception as exc:
                print(tui.coral(f"\n  [Live LLM error: {type(exc).__name__}: {exc}]"))
                print(tui.slate("  [Switching smoothly to local ReAct agentic engine...]\n"))
                prefer_live = False
                mode_short = "ReAct AI"

        had_cart = bool(local_agent.state.cart)
        out = local_agent.handle_turn(user_input)
        is_receipt = "STRUK PESANAN" in out["answer"] or "ORDER RECEIPT" in out["answer"]
        frame += 1

        # Refresh town scene when cart state changes or on checkout celebration!
        if is_receipt or (bool(local_agent.state.cart) != had_cart):
            if animate and is_receipt and tui.is_interactive_tty():
                tui.play_town_animation(
                    frames=6, delay=0.12, theme=theme, cart_count=0, celebrate=True, clear_screen=False
                )
            else:
                print()
                _print_hud(frame, mode_short, local_agent, theme, celebrate=is_receipt)

        print(
            "\n"
            + tui.render_agent_card(
                language_name=out["language_name"],
                thoughts=out["thoughts"],
                tool_calls=out["tool_calls"],
                answer=out["answer"],
                is_receipt=is_receipt,
            )
            + "\n"
        )


def run_demo() -> int:
    print("== [1/2] Offline Project Check (run.py --check) ==")
    chk = subprocess.run([sys.executable, str(ROOT / "run.py"), "--check"], cwd=str(ROOT))
    if chk.returncode != 0:
        return chk.returncode

    print("\n== [2/2] Multi-turn ReAct Warung Demo (ID / JV / EN + Ordering + Member Combo) ==")
    agent = WarungLocalAgent()
    turns = [
        "permisi mbak, mau beli makanan murah yang mana ya?",
        "kulo tumbas nasi goreng spesial",
        "tambah es teh manis 2, saya member NRM-001",
        "bayar",
        "Now recommend a 30000 combo for me to try new dishes!",
    ]
    for idx, q in enumerate(turns, 1):
        print(f"\n--- Turn {idx} ---")
        print(f"You > {q}")
        out = agent.handle_turn(q)
        print(f"[Language: {out['language_name']}]")
        for thought in out["thoughts"]:
            print(f"[Thought] {thought}")
        for tc in out["tool_calls"]:
            print(f"[Tool] {tc['name']}({json.dumps(tc['args'])})")
        print(f"Agent: {out['answer']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive multilingual Warung Nirmala AI Agent.")
    parser.add_argument("question", nargs="?", help="Optional single-turn question")
    parser.add_argument("--check", action="store_true", help="Run run.py --check")
    parser.add_argument("--demo", action="store_true", help="Run non-interactive multi-turn demo")
    parser.add_argument("--local", action="store_true", help="Use local ReAct agentic engine (no API)")
    parser.add_argument("--live", action="store_true", help="Try live Strands LLM first")
    parser.add_argument("--no-anim", action="store_true", help="Disable town ASCII animations")
    args = parser.parse_args()

    if args.check:
        return subprocess.call([sys.executable, str(ROOT / "run.py"), "--check"], cwd=str(ROOT))
    if args.demo:
        return run_demo()

    if args.question:
        if args.live:
            return subprocess.call([sys.executable, str(ROOT / "run.py"), args.question], cwd=str(ROOT))
        if not args.local:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "run.py"), args.question],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                print(proc.stdout.rstrip())
                return 0
            err = (proc.stderr or proc.stdout).strip().splitlines()
            print(f"[Live LLM unavailable: {err[-1] if err else 'error'} -> using local ReAct agent]\n")
        agent = WarungLocalAgent()
        out = agent.handle_turn(args.question)
        print(f"[Language: {out['language_name']}]")
        for thought in out["thoughts"]:
            print(f"[Thought] {thought}")
        for tc in out["tool_calls"]:
            print(f"[Tool] {tc['name']}({json.dumps(tc['args'])})")
        print(f"Agent: {out['answer']}")
        return 0

    return interactive_chat(prefer_live=args.live, animate=not args.no_anim)


if __name__ == "__main__":
    raise SystemExit(main())
