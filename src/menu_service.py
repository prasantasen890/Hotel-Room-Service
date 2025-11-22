from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .database import MongoManager


@dataclass
class OrderCheckResult:
    fulfilled_items: List[Dict]
    missing_items: List[str]
    dietary_conflicts: List[str]
    unavailable_items: List[str]
    estimated_prep_time: int


class MenuService:
    def __init__(self, mongo: MongoManager) -> None:
        self.mongo = mongo

    def search_menu(
        self,
        query: Optional[str] = None,
        dietary_prefs: Optional[List[str]] = None,
        meal_period: Optional[str] = None,
    ) -> List[Dict]:
        return self.mongo.lookup_menu(query=query, dietary_prefs=dietary_prefs, meal_period=meal_period)

    def describe_items(self, items: List[Dict]) -> str:
        if not items:
            return "I could not find matching items."
        lines = []
        for item in items[:6]:
            tags = ", ".join(item.get("dietary_tags", [])) or "no specific dietary tags"
            lines.append(
                f"{item['name']} (${item['price']:.2f}) — {item['description']} "
                f"[Dietary: {tags}; Available periods: {', '.join(item.get('meal_periods', []))}]"
            )
        if len(items) > 6:
            lines.append(f"...and {len(items) - 6} more choices. Let me know if you'd like a deeper cut.")
        return "\n".join(lines)

    def check_order(
        self,
        requested_items: List[Tuple[str, int]],
        dietary_prefs: Optional[List[str]] = None,
    ) -> OrderCheckResult:
        dietary_prefs = [d.lower() for d in (dietary_prefs or [])]
        names = [name for name, _ in requested_items]
        menu_records = self.mongo.find_items_by_name(names)
        found_by_name = {doc["name"]: doc for doc in menu_records}

        missing = [name for name in names if name not in found_by_name]
        unavailable = []
        conflicts = []
        longest_prep = 0

        fulfilled: List[Dict] = []
        for name, qty in requested_items:
            menu_item = found_by_name.get(name)
            if not menu_item:
                continue
            if not menu_item.get("available", True) or menu_item.get("inventory", 0) < qty:
                unavailable.append(name)
                continue
            if dietary_prefs:
                tags = [tag.lower() for tag in menu_item.get("dietary_tags", [])]
                for pref in dietary_prefs:
                    if pref not in tags:
                        conflicts.append(f"{name} may not meet the {pref} preference.")
                        break
            longest_prep = max(longest_prep, menu_item.get("prep_time_minutes", 0))
            fulfilled.append({"name": name, "quantity": qty, "price": menu_item.get("price", 0.0)})

        return OrderCheckResult(
            fulfilled_items=fulfilled,
            missing_items=missing,
            dietary_conflicts=conflicts,
            unavailable_items=unavailable,
            estimated_prep_time=longest_prep,
        )

