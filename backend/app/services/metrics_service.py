import time
from typing import Dict, List
from collections import defaultdict
from datetime import datetime, timedelta

class MetricsService:
    def __init__(self):
        self.query_times = []
        self.token_usage = defaultdict(int)
        self.error_counts = defaultdict(int)
        self.start_time = datetime.now()

    def record_query_time(self, duration: float):
        """Record query processing time"""
        self.query_times.append({
            'duration': duration,
            'timestamp': datetime.now()
        })
        # Keep only last 1000 queries
        if len(self.query_times) > 1000:
            self.query_times = self.query_times[-1000:]

    def record_token_usage(self, model: str, tokens: int):
        """Record token usage for a model"""
        self.token_usage[model] += tokens

    def record_error(self, error_type: str):
        """Record an error occurrence"""
        self.error_counts[error_type] += 1

    def get_average_query_time(self) -> float:
        """Calculate average query time"""
        if not self.query_times:
            return 0.0
        recent_times = [q['duration'] for q in self.query_times[-100:]]
        return sum(recent_times) / len(recent_times)

    def get_p95_query_time(self) -> float:
        """Calculate 95th percentile query time"""
        if not self.query_times:
            return 0.0
        recent_times = sorted([q['duration'] for q in self.query_times[-100:]])
        index = int(len(recent_times) * 0.95)
        return recent_times[index]

    def get_total_token_usage(self) -> Dict[str, int]:
        """Get total token usage by model"""
        return dict(self.token_usage)

    def get_error_rates(self) -> Dict[str, int]:
        """Get error counts by type"""
        return dict(self.error_counts)

    def get_uptime(self) -> float:
        """Get system uptime in seconds"""
        return (datetime.now() - self.start_time).total_seconds()

    def get_metrics_summary(self) -> Dict:
        """Get comprehensive metrics summary"""
        return {
            'average_query_time_ms': round(self.get_average_query_time() * 1000, 2),
            'p95_query_time_ms': round(self.get_p95_query_time() * 1000, 2),
            'total_token_usage': self.get_total_token_usage(),
            'error_counts': self.get_error_rates(),
            'uptime_seconds': self.get_uptime(),
            'total_queries': len(self.query_times),
            'queries_per_minute': self._calculate_queries_per_minute()
        }

    def _calculate_queries_per_minute(self) -> float:
        """Calculate queries per minute over last hour"""
        one_hour_ago = datetime.now() - timedelta(hours=1)
        recent_queries = [q for q in self.query_times if q['timestamp'] > one_hour_ago]
        return len(recent_queries) / 60 if recent_queries else 0.0


metrics_service = MetricsService()
