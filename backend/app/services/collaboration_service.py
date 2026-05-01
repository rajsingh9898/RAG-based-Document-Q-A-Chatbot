from typing import Dict, List, Set
from datetime import datetime
import json

class CollaborationService:
    def __init__(self):
        # Active users per document
        self.document_users: Dict[str, Set[str]] = {}
        # User sessions
        self.user_sessions: Dict[str, dict] = {}
        # Cursor positions per document
        self.cursors: Dict[str, Dict[str, dict]] = {}
        # Real-time messages
        self.messages: List[dict] = []

    def user_join_document(self, document_id: str, user_id: str, user_name: str) -> dict:
        """User joins a document for collaboration"""
        if document_id not in self.document_users:
            self.document_users[document_id] = set()
        
        self.document_users[document_id].add(user_id)
        
        self.user_sessions[user_id] = {
            "user_id": user_id,
            "user_name": user_name,
            "document_id": document_id,
            "joined_at": datetime.now().isoformat()
        }

        return {
            "action": "user_joined",
            "user_id": user_id,
            "user_name": user_name,
            "document_id": document_id,
            "active_users": list(self.document_users[document_id])
        }

    def user_leave_document(self, document_id: str, user_id: str) -> dict:
        """User leaves a document"""
        if document_id in self.document_users:
            self.document_users[document_id].discard(user_id)
            if not self.document_users[document_id]:
                del self.document_users[document_id]

        if user_id in self.user_sessions:
            del self.user_sessions[user_id]

        # Remove cursor
        if document_id in self.cursors and user_id in self.cursors[document_id]:
            del self.cursors[document_id][user_id]

        return {
            "action": "user_left",
            "user_id": user_id,
            "document_id": document_id,
            "active_users": list(self.document_users.get(document_id, []))
        }

    def update_cursor_position(
        self,
        document_id: str,
        user_id: str,
        position: int,
        selection: dict = None
    ) -> dict:
        """Update user's cursor position"""
        if document_id not in self.cursors:
            self.cursors[document_id] = {}

        self.cursors[document_id][user_id] = {
            "user_id": user_id,
            "user_name": self.user_sessions.get(user_id, {}).get("user_name", "Unknown"),
            "position": position,
            "selection": selection,
            "updated_at": datetime.now().isoformat()
        }

        return {
            "action": "cursor_update",
            "document_id": document_id,
            "cursor": self.cursors[document_id][user_id]
        }

    def send_message(self, document_id: str, user_id: str, message: str) -> dict:
        """Send a real-time collaboration message"""
        msg = {
            "id": str(hash(f"{document_id}{user_id}{datetime.now()}")),
            "document_id": document_id,
            "user_id": user_id,
            "user_name": self.user_sessions.get(user_id, {}).get("user_name", "Unknown"),
            "message": message,
            "timestamp": datetime.now().isoformat()
        }

        self.messages.append(msg)
        # Keep only last 100 messages
        if len(self.messages) > 100:
            self.messages = self.messages[-100:]

        return {
            "action": "new_message",
            "message": msg
        }

    def get_document_state(self, document_id: str) -> dict:
        """Get current state of document collaboration"""
        return {
            "document_id": document_id,
            "active_users": list(self.document_users.get(document_id, [])),
            "cursors": list(self.cursors.get(document_id, {}).values()),
            "recent_messages": [m for m in self.messages if m["document_id"] == document_id][-10:]
        }

    def get_user_activity(self, user_id: str) -> dict:
        """Get user's current activity"""
        session = self.user_sessions.get(user_id)
        if not session:
            return {"user_id": user_id, "active": False}

        return {
            "user_id": user_id,
            "active": True,
            "document_id": session["document_id"],
            "joined_at": session["joined_at"]
        }


collaboration_service = CollaborationService()
