"""
Metrics collection system for performance monitoring
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
import statistics


@dataclass
class Metric:
    """Represents a single metric data point"""

    name: str
    value: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class MetricSummary:
    """Statistical summary of a metric"""

    name: str
    count: int
    min: float
    max: float
    mean: float
    median: float
    p95: float
    p99: float


class MetricsCollector:
    """
    Collects and aggregates metrics for monitoring

    Features:
    - Counter metrics (increments)
    - Gauge metrics (current values)
    - Histogram metrics (distributions)
    - Timing metrics (durations)
    - Percentile calculations
    """

    def __init__(self, retention_minutes: int = 60, max_samples: int = 10000):
        """
        Initialize metrics collector

        Args:
            retention_minutes: How long to keep metrics in memory
            max_samples: Maximum samples to keep per metric
        """
        self.retention_minutes = retention_minutes
        self.max_samples = max_samples

        # Storage
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=max_samples)
        )
        self._timers: Dict[str, List[float]] = defaultdict(list)

    def increment(self, name: str, value: int = 1, tags: Optional[Dict[str, str]] = None):
        """
        Increment a counter metric

        Args:
            name: Metric name
            value: Increment amount
            tags: Optional tags for filtering
        """
        key = self._make_key(name, tags)
        self._counters[key] += value

    def gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """
        Set a gauge metric

        Args:
            name: Metric name
            value: Current value
            tags: Optional tags
        """
        key = self._make_key(name, tags)
        self._gauges[key] = value

    def histogram(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """
        Add a value to a histogram

        Args:
            name: Metric name
            value: Value to record
            tags: Optional tags
        """
        key = self._make_key(name, tags)
        self._histograms[key].append(
            Metric(name=name, value=value, tags=tags or {})
        )

    def timing(self, name: str, duration_ms: float, tags: Optional[Dict[str, str]] = None):
        """
        Record a timing metric

        Args:
            name: Metric name
            duration_ms: Duration in milliseconds
            tags: Optional tags
        """
        key = self._make_key(name, tags)
        self._timers[key].append(duration_ms)

        # Also add to histogram for percentile calculations
        self.histogram(f"{name}_duration", duration_ms, tags)

    def get_counter(self, name: str, tags: Optional[Dict[str, str]] = None) -> int:
        """Get counter value"""
        key = self._make_key(name, tags)
        return self._counters.get(key, 0)

    def get_gauge(self, name: str, tags: Optional[Dict[str, str]] = None) -> Optional[float]:
        """Get gauge value"""
        key = self._make_key(name, tags)
        return self._gauges.get(key)

    def get_histogram_summary(
        self, name: str, tags: Optional[Dict[str, str]] = None
    ) -> Optional[MetricSummary]:
        """
        Get statistical summary of a histogram

        Returns:
            MetricSummary with percentiles and statistics
        """
        key = self._make_key(name, tags)
        metrics = self._histograms.get(key)

        if not metrics:
            return None

        values = [m.value for m in metrics]
        sorted_values = sorted(values)
        count = len(sorted_values)

        return MetricSummary(
            name=name,
            count=count,
            min=min(sorted_values),
            max=max(sorted_values),
            mean=statistics.mean(sorted_values),
            median=statistics.median(sorted_values),
            p95=self._percentile(sorted_values, 0.95),
            p99=self._percentile(sorted_values, 0.99),
        )

    def get_all_metrics(self) -> Dict[str, Any]:
        """
        Get all metrics as a dictionary

        Returns:
            Dictionary with all metric types and their values
        """
        return {
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "histograms": {
                name: {
                    "count": len(metrics),
                    "latest": metrics[-1].value if metrics else None,
                    "summary": self.get_histogram_summary(name),
                }
                for name, metrics in self._histograms.items()
            },
            "timers": {
                name: {
                    "count": len(times),
                    "total_ms": sum(times),
                    "avg_ms": statistics.mean(times) if times else 0,
                    "min_ms": min(times) if times else 0,
                    "max_ms": max(times) if times else 0,
                }
                for name, times in self._timers.items()
            },
        }

    def reset(self):
        """Reset all metrics"""
        self._counters.clear()
        self._gauges.clear()
        self._histograms.clear()
        self._timers.clear()

    def cleanup_old_metrics(self):
        """Remove metrics older than retention period"""
        cutoff = datetime.utcnow() - timedelta(minutes=self.retention_minutes)

        for metrics in self._histograms.values():
            while metrics and metrics[0].timestamp < cutoff:
                metrics.popleft()

    @staticmethod
    def _make_key(name: str, tags: Optional[Dict[str, str]]) -> str:
        """Create unique key from name and tags"""
        if not tags:
            return name
        tag_str = ",".join(f"{k}={v}" for k, v in sorted(tags.items()))
        return f"{name}[{tag_str}]"

    @staticmethod
    def _percentile(sorted_values: List[float], percentile: float) -> float:
        """Calculate percentile from sorted values"""
        if not sorted_values:
            return 0.0
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]


class Timer:
    """
    Context manager for timing code blocks

    Usage:
        with Timer(metrics_collector, "operation_name"):
            # code to time
            pass
    """

    def __init__(
        self,
        metrics: MetricsCollector,
        name: str,
        tags: Optional[Dict[str, str]] = None,
    ):
        self.metrics = metrics
        self.name = name
        self.tags = tags
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration_ms = (time.time() - self.start_time) * 1000
            self.metrics.timing(self.name, duration_ms, self.tags)


# Singleton instance
metrics_collector = MetricsCollector()


# Common metric names (constants for consistency)
class MetricNames:
    """Standard metric names used throughout the application"""

    # Agent metrics
    AGENT_REQUESTS = "agent.requests"
    AGENT_ERRORS = "agent.errors"
    AGENT_LATENCY = "agent.latency"
    AGENT_TOKENS = "agent.tokens"

    # Component metrics
    COMPONENT_CREATED = "component.created"
    COMPONENT_UPDATED = "component.updated"
    COMPONENT_DELETED = "component.deleted"
    COMPONENT_VALIDATION_ERRORS = "component.validation_errors"

    # State metrics
    STATE_READS = "state.reads"
    STATE_WRITES = "state.writes"
    STATE_SIZE = "state.size_bytes"

    # WebSocket metrics
    WS_CONNECTIONS = "websocket.connections"
    WS_MESSAGES_SENT = "websocket.messages_sent"
    WS_MESSAGES_RECEIVED = "websocket.messages_received"
    WS_ERRORS = "websocket.errors"

    # HTTP metrics
    HTTP_REQUESTS = "http.requests"
    HTTP_ERRORS = "http.errors"
    HTTP_LATENCY = "http.latency"
