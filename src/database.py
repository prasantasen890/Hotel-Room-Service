import json
import pathlib
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus, urlparse, urlunparse

from pymongo import MongoClient
from pymongo.collection import Collection


def fix_mongodb_uri(uri: str) -> str:
    """
    Fix MongoDB URI by properly encoding username and password.
    Handles special characters in credentials that need URL encoding.
    """
    if not uri or not ('@' in uri and '://' in uri):
        return uri  # No credentials to encode or invalid format
    
    try:
        # Parse the URI
        parsed = urlparse(uri)
        
        # If username/password are already in the netloc, extract and encode them
        if '@' in parsed.netloc:
            # Split netloc into auth and host
            auth_part, host_part = parsed.netloc.rsplit('@', 1)
            
            if ':' in auth_part:
                username, password = auth_part.split(':', 1)
                # URL encode username and password
                username_encoded = quote_plus(username)
                password_encoded = quote_plus(password)
                # Reconstruct netloc
                new_netloc = f"{username_encoded}:{password_encoded}@{host_part}"
            else:
                # Only username, no password
                new_netloc = f"{quote_plus(auth_part)}@{host_part}"
            
            # Reconstruct the URI
            new_parsed = parsed._replace(netloc=new_netloc)
            return urlunparse(new_parsed)
        else:
            return uri  # No credentials in URI
    except Exception:
        # If parsing fails, return original URI
        return uri


class MongoManager:
    """Lightweight wrapper around MongoDB collections used by the agent."""

    def __init__(self, uri: str, db_name: str, seed_path: Optional[str] = None) -> None:
        # Fix URI encoding for username/password with special characters
        fixed_uri = fix_mongodb_uri(uri)
        self._client = MongoClient(fixed_uri, uuidRepresentation="standard")
        self._db = self._client[db_name]
        self.menu: Collection = self._db["menu_items"]
        self.interactions: Collection = self._db["interactions"]
        if seed_path:
            self.seed_menu(seed_path)

    def seed_menu(self, seed_path: str) -> None:
        """Populate the menu collection if empty."""
        if self.menu.estimated_document_count():
            return

        path = pathlib.Path(seed_path)
        if not path.exists():
            raise FileNotFoundError(f"Menu seed file not found: {seed_path}")

        with path.open("r", encoding="utf-8") as fh:
            records: List[Dict[str, Any]] = json.load(fh)

        now = datetime.utcnow()
        for record in records:
            record.setdefault("available", True)
            record["dietary_tags"] = [tag.lower() for tag in record.get("dietary_tags", [])]
            record["meal_periods"] = [period.lower() for period in record.get("meal_periods", [])]
            record["created_at"] = now
            record["updated_at"] = now
            record["times_ordered"] = 0

        if records:
            self.menu.insert_many(records)
            self.menu.create_index(
                [("name", "text"), ("description", "text"), ("category", "text")],
                name="menu_text_idx",
            )

    def lookup_menu(
        self,
        query: Optional[str] = None,
        dietary_prefs: Optional[List[str]] = None,
        meal_period: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return menu items that match optional filters."""
        filters: Dict[str, Any] = {"available": True}
        if query:
            filters["$or"] = [
                {"name": {"$regex": query, "$options": "i"}},
                {"description": {"$regex": query, "$options": "i"}},
                {"category": {"$regex": query, "$options": "i"}},
            ]
        if dietary_prefs:
            filters["dietary_tags"] = {"$all": [pref.lower() for pref in dietary_prefs]}
        if meal_period:
            filters["meal_periods"] = {"$in": [meal_period.lower()]}

        cursor = self.menu.find(filters).sort("category", 1)
        return list(cursor)

    def find_items_by_name(self, names: List[str]) -> List[Dict[str, Any]]:
        """Fetch menu documents for specific item names."""
        if not names:
            return []
        cursor = self.menu.find({"name": {"$in": names}})
        return list(cursor)

    def increment_orders(self, ordered_names: List[str]) -> None:
        if not ordered_names:
            return
        self.menu.update_many(
            {"name": {"$in": ordered_names}},
            {
                "$inc": {"times_ordered": 1, "inventory": -1},
                "$set": {"updated_at": datetime.utcnow()},
            },
        )

    def log_interaction(
        self,
        conversation_id: str,
        role: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        payload = {
            "conversation_id": conversation_id,
            "role": role,
            "message": message,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow(),
        }
        self.interactions.insert_one(payload)

    def fetch_history(self, conversation_id: str) -> List[Dict[str, Any]]:
        cursor = self.interactions.find(
            {"conversation_id": conversation_id}
        ).sort("timestamp", 1)
        return list(cursor)

