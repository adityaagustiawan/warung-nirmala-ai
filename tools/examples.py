"""Example solutions for the mini challenge, built on the member data.

Switch them all on at once: remove the "#" in front of `examples,` in
agent/agent.py. They are examples only: each team builds its own tool.
"""

import json
from datetime import date
from pathlib import Path

from strands import tool

MEMBERS_FILE = Path(__file__).resolve().parent.parent / "data" / "members.json"


def load_members() -> dict:
    """Read data/members.json. Not a tool: the agent cannot call it."""
    return json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))


def find_member(data: dict, member_id: str) -> dict | None:
    """The member with this ID, such as "NRM-001", or None."""
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            return member
    return None


# For members ---------------------------------------------------------------


@tool
def member_summary(member_id: str) -> dict:
    """Sum up one member's visits in November: how often, how much, and favourites.

    Call it when a member asks what they usually order, how much they spent
    or how often they came. `member_id` looks like NRM-001. If the user gives
    no member ID, ask for it.
    """
    member = find_member(load_members(), member_id)
    if member is None:
        return {"message": f"No member with ID {member_id}"}

    dishes = {}
    for purchase in member["transactions"]:
        for item in purchase["items"]:
            dishes[item["name"]] = dishes.get(item["name"], 0) + item["qty"]
    favourites = sorted(dishes, key=dishes.get, reverse=True)[:3]

    return {
        "name": member["name"],
        "visits": len(member["transactions"]),
        "total_spent": sum(p["total"] for p in member["transactions"]),
        "favourite_dishes": [{"name": d, "times_ordered": dishes[d]} for d in favourites],
        "last_visit": member["transactions"][-1]["date"],
    }


@tool
def best_coupon(member_id: str, order_total: int) -> dict:
    """Pick the coupon that saves a member the most on an order, and what they pay.

    Call it when a member asks which coupon to use or how much an order costs
    with their points. `member_id` looks like NRM-001. `order_total` is the
    price of the order in rupiah, as a number: 45 thousand is 45000.
    """
    data = load_members()
    member = find_member(data, member_id)
    if member is None:
        return {"message": f"No member with ID {member_id}"}

    points = member["points_balance"]
    usable = [
        coupon for coupon in data["program"]["coupons"]
        if coupon["points"] <= points and coupon["discount"] < order_total
    ]
    if not usable:
        return {"name": member["name"], "points": points, "message": "No coupon fits this order yet"}

    best = max(usable, key=lambda coupon: coupon["discount"])
    to_pay = order_total - best["discount"]
    earned = to_pay // 1000  # 1 point for every Rp 1.000 paid
    return {
        "name": member["name"],
        "coupon": best["code"],
        "discount": best["discount"],
        "to_pay": to_pay,
        "points_now": points,
        "points_after": points - best["points"] + earned,
    }


# For the owner -------------------------------------------------------------


@tool
def best_sellers(top: int = 5) -> dict:
    """Rank the dishes members bought most in November, with the money each made.

    For the owner. Call it when the owner asks what sells best or worst.
    `top` is how many dishes to show.
    """
    sold = {}
    for member in load_members()["members"]:
        for purchase in member["transactions"]:
            for item in purchase["items"]:
                count, money = sold.get(item["name"], (0, 0))
                sold[item["name"]] = (count + item["qty"], money + item["qty"] * item["price"])

    ranking = sorted(sold.items(), key=lambda pair: pair[1][0], reverse=True)
    return {
        "month": "November 2026",
        "best_sellers": [
            {"name": name, "portions": count, "revenue": money}
            for name, (count, money) in ranking[:top]
        ],
    }


@tool
def top_members(top: int = 3) -> dict:
    """Rank the members who spent the most in November.

    For the owner, for example to choose who gets a reward. Call it when the
    owner asks for the best or most loyal customers. `top` is how many to show.
    """
    ranking = []
    for member in load_members()["members"]:
        ranking.append({
            "member_id": member["member_id"],
            "name": member["name"],
            "visits": len(member["transactions"]),
            "spent": sum(p["total"] for p in member["transactions"]),
        })
    ranking.sort(key=lambda row: row["spent"], reverse=True)
    return {"month": "November 2026", "top_members": ranking[:top]}


@tool
def members_to_win_back(days: int = 14) -> dict:
    """List members who have not come back for a while, counted to 30 November.

    For the owner, for example to send them a promo. Call it when the owner
    asks who has not visited lately. `days` is how long without a visit.
    """
    data = load_members()
    end = date.fromisoformat(data["program"]["period"]["to"])
    away = []
    for member in data["members"]:
        last = date.fromisoformat(member["transactions"][-1]["date"])
        if (end - last).days >= days:
            away.append({
                "member_id": member["member_id"],
                "name": member["name"],
                "last_visit": last.isoformat(),
                "days_away": (end - last).days,
                "points": member["points_balance"],
            })
    away.sort(key=lambda row: row["days_away"], reverse=True)
    return {"counted_to": end.isoformat(), "away_at_least_days": days, "members": away}
