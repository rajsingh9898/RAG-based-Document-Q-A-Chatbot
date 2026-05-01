from typing import List, Optional
from datetime import datetime
from enum import Enum

class ActionType(str, Enum):
    UPLOAD = "upload"
    DELETE = "delete"
    QUERY = "query"
    SHARE = "share"
    DOWNLOAD = "download"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    SETTINGS_CHANGE = "settings_change"


class AuditLog:
    def __init__(self):
        self.logs = []

    def log_action(
        self,
        user_id: str,
        action: ActionType,
        resource_type: str,
        resource_id: str,
        details: Optional[dict] = None,
        ip_address: Optional[str] = None
    ):
        """Log an action to the audit log"""
        log_entry = {
            "id": str(hash(f"{user_id}_{action}_{resource_id}_{datetime.now()}")),
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details or {},
            "ip_address": ip_address,
            "timestamp": datetime.now().isoformat()
        }
        self.logs.append(log_entry)
        # Keep only last 10,000 logs
        if len(self.logs) > 10000:
            self.logs = self.logs[-10000:]

    def get_user_logs(
        self,
        user_id: str,
        limit: int = 100,
        action_type: Optional[ActionType] = None
    ) -> List[dict]:
        """Get audit logs for a specific user"""
        user_logs = [log for log in self.logs if log["user_id"] == user_id]
        if action_type:
            user_logs = [log for log in user_logs if log["action"] == action_type]
        return user_logs[-limit:]

    def get_resource_logs(
        self,
        resource_type: str,
        resource_id: str,
        limit: int = 100
    ) -> List[dict]:
        """Get audit logs for a specific resource"""
        resource_logs = [
            log for log in self.logs
            if log["resource_type"] == resource_type and log["resource_id"] == resource_id
        ]
        return resource_logs[-limit:]

    def get_all_logs(
        self,
        limit: int = 100,
        offset: int = 0,
        action_type: Optional[ActionType] = None
    ) -> List[dict]:
        """Get all audit logs with pagination"""
        logs = self.logs
        if action_type:
            logs = [log for log in logs if log["action"] == action_type]
        return logs[offset:offset + limit]

    def search_logs(
        self,
        query: str,
        limit: int = 100
    ) -> List[dict]:
        """Search audit logs by query string"""
        query_lower = query.lower()
        matching_logs = [
            log for log in self.logs
            if query_lower in log["user_id"].lower()
            or query_lower in log["resource_id"].lower()
            or query_lower in str(log["details"]).lower()
        ]
        return matching_logs[-limit:]


audit_service = AuditLog()
