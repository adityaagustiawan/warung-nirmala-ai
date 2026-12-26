"""Custom tool for the AWS SBG Study Jam mini challenge: Warung Nirmala member combo."""

import json
from pathlib import Path

from strands import tool

from agent import rag

MEMBERS_FILE = Path(__file__).resolve().parent.parent / "data" / "members.json"


def _parse_price(price_text: str) -> int:
    """Convert menu price text like 'Rp 22.000' into an integer 22000."""
    return int(price_text.replace("Rp", "").replace(".", "").strip())


def _load_members() -> dict:
    """Load Nirmala Member program rules and member purchase history."""
    return json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))


def _find_member(data: dict, member_id: str) -> dict | None:
    """Find a member by ID (case-insensitive), or return None."""
    target = member_id.upper().strip()
    for member in data["members"]:
        if member["member_id"] == target:
            return member
    return None


def _member_order_counts(member: dict) -> dict[str, int]:
    """Count how many portions of each dish the member ordered in November."""
    counts: dict[str, int] = {}
    for tx in member["transactions"]:
        for item in tx["items"]:
            counts[item["name"]] = counts.get(item["name"], 0) + item["qty"]
    return counts


def _best_coupon_for(coupons: list[dict], points: int, subtotal: int) -> dict | None:
    """Return the highest-discount coupon eligible for these points and subtotal."""
    usable = [
        c for c in coupons
        if c["points"] <= points and c["discount"] < subtotal
    ]
    if not usable:
        return None
    return max(usable, key=lambda c: c["discount"])


def _dish_score(dish_name: str, counts: dict[str, int], try_new: bool) -> int:
    """Score a dish based on whether the member wants favorites or new dishes."""
    ordered = counts.get(dish_name, 0)
    if try_new:
        return 100 if ordered == 0 else max(0, 10 - ordered)
    return ordered


@tool
def recommend_member_combo(
    member_id: str,
    budget: int = 35000,
    try_new: bool = False,
) -> dict:
    """Recommend a personalized Warung Nirmala meal combo for a member within their budget.

    Combines the Warung Nirmala menu with a member's November order history, points
    balance, and eligible coupons to build a meal combo (main dish + drink + optional
    snack) whose final price after coupon discount fits the member's budget.

    Call this tool ONLY when a member asks for a personalized meal combo, paket hemat,
    budget meal recommendation, or food pairing using their member ID / points.
    Do NOT call this for listing the full menu (use list_food), general cravings
    without a member ID (use search_menu), or date questions (use get_current_date).

    Args:
        member_id: Nirmala Member ID such as "NRM-001". If the user did not give
            their member ID, ask for it before calling this tool.
        budget: Maximum amount in Rupiah the member wants to pay after coupon
            discount (e.g. 25000 for Rp 25.000). Defaults to 35000 if not stated.
        try_new: Set to True when the member wants to discover dishes they have
            never ordered before; False (default) to prioritize their favorites.
    """
    if budget <= 0:
        return {"message": "Budget must be greater than 0 Rupiah."}

    data = _load_members()
    member = _find_member(data, member_id)
    if member is None:
        return {"message": f"No member found with ID {member_id}."}

    menu_items = [
        {**item, "price_int": _parse_price(item["price"])}
        for item in rag.list_items(rag.ensure_index())
    ]
    mains = [m for m in menu_items if m["category"] == "Makanan"]
    drinks = [m for m in menu_items if m["category"] == "Minuman"]
    snacks = [m for m in menu_items if m["category"] == "Camilan"]

    counts = _member_order_counts(member)
    points = member["points_balance"]
    coupons = data["program"]["coupons"]

    candidates: list[tuple[tuple, list[dict], int, dict | None, int]] = []

    # Build 3-item (main + drink + snack) and 2-item (main + drink) combos.
    for main in mains:
        for drink in drinks:
            combos_to_try = [[main, drink]] + [[main, drink, snack] for snack in snacks]
            for combo in combos_to_try:
                subtotal = sum(d["price_int"] for d in combo)
                coupon = _best_coupon_for(coupons, points, subtotal)
                discount = coupon["discount"] if coupon else 0
                final_price = subtotal - discount
                if final_price <= budget:
                    taste = sum(_dish_score(d["name"], counts, try_new) for d in combo)
                    untried = sum(1 for d in combo if counts.get(d["name"], 0) == 0)
                    rank = (
                        (untried, taste, len(combo), subtotal)
                        if try_new
                        else (taste, len(combo), subtotal)
                    )
                    candidates.append((rank, combo, subtotal, coupon, final_price))

    # Fallback: single main dish if no main + drink combo fits the budget.
    if not candidates:
        for main in mains:
            subtotal = main["price_int"]
            coupon = _best_coupon_for(coupons, points, subtotal)
            discount = coupon["discount"] if coupon else 0
            final_price = subtotal - discount
            if final_price <= budget:
                taste = _dish_score(main["name"], counts, try_new)
                rank = (taste, 1, subtotal)
                candidates.append((rank, [main], subtotal, coupon, final_price))

    if not candidates:
        min_final = None
        for main in mains:
            for drink in drinks:
                sub = main["price_int"] + drink["price_int"]
                c = _best_coupon_for(coupons, points, sub)
                net = sub - (c["discount"] if c else 0)
                if min_final is None or net < min_final:
                    min_final = net
        budget_fmt = f"Rp {budget:,}".replace(",", ".")
        min_fmt = f"Rp {min_final:,}".replace(",", ".")
        return {
            "member_id": member["member_id"],
            "member_name": member["name"],
            "budget": budget,
            "points_before": points,
            "message": (
                f"Budget {budget_fmt} is too low even after member coupons. "
                f"Minimum needed for a main + drink combo is {min_fmt}."
            ),
        }

    _, best_combo, subtotal, coupon, final_price = max(candidates, key=lambda row: row[0])
    points_used = coupon["points"] if coupon else 0
    points_earned = final_price // 1000  # 1 point per Rp 1.000 paid after discount

    return {
        "member_id": member["member_id"],
        "member_name": member["name"],
        "mode": "try_new" if try_new else "favorites",
        "budget": budget,
        "combo": [
            {
                "name": item["name"],
                "category": item["category"],
                "price": item["price"],
                "price_rupiah": item["price_int"],
                "times_ordered_in_november": counts.get(item["name"], 0),
                "is_new_for_member": counts.get(item["name"], 0) == 0,
            }
            for item in best_combo
        ],
        "subtotal": subtotal,
        "coupon_applied": (
            {
                "code": coupon["code"],
                "points_used": points_used,
                "discount": coupon["discount"],
            }
            if coupon
            else None
        ),
        "final_price": final_price,
        "remaining_budget": budget - final_price,
        "points_before": points,
        "points_earned": points_earned,
        "points_after": points - points_used + points_earned,
    }
