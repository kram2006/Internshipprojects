"""
Prometheus metrics for monitoring
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from typing import Dict, Any
import time

# Define metrics
request_counter = Counter(
    'rag_requests_total',
    'Total number of RAG requests',
    ['source']  # rag, cache, semantic_cache
)

request_duration = Histogram(
    'rag_request_duration_seconds',
    'Request duration in seconds',
    ['source'],
    buckets=[0.1, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0]
)

token_usage = Counter(
    'rag_tokens_total',
    'Total tokens used',
    ['type']  # input, output
)

error_counter = Counter(
    'rag_errors_total',
    'Total number of errors',
    ['error_type']
)

cache_hits = Counter(
    'rag_cache_hits_total',
    'Total cache hits',
    ['cache_type']  # fingerprint, semantic
)

active_requests = Gauge(
    'rag_active_requests',
    'Number of active requests'
)

class MetricsTracker:
    """Track and expose Prometheus metrics"""
    
    def __init__(self):
        """Initialize metrics tracker"""
        self.start_time = None
        print("✅ Prometheus metrics initialized")
    
    def track_request(self, source: str):
        """Track a request"""
        request_counter.labels(source=source).inc()
        active_requests.inc()
    
    def track_duration(self, source: str, duration: float):
        """Track request duration"""
        request_duration.labels(source=source).observe(duration)
    
    def track_tokens(self, input_tokens: int, output_tokens: int):
        """Track token usage"""
        token_usage.labels(type='input').inc(input_tokens)
        token_usage.labels(type='output').inc(output_tokens)
    
    def track_error(self, error_type: str):
        """Track an error"""
        error_counter.labels(error_type=error_type).inc()
    
    def track_cache_hit(self, cache_type: str):
        """Track cache hit"""
        cache_hits.labels(cache_type=cache_type).inc()
    
    def complete_request(self):
        """Mark request as complete"""
        active_requests.dec()
    
    def get_metrics(self) -> bytes:
        """Get current metrics in Prometheus format"""
        return generate_latest()
    
    def get_content_type(self) -> str:
        """Get Prometheus content type"""
        return CONTENT_TYPE_LATEST


# Singleton instance
_metrics_tracker = None

def get_metrics_tracker() -> MetricsTracker:
    """Get or create singleton metrics tracker"""
    global _metrics_tracker
    if _metrics_tracker is None:
        _metrics_tracker = MetricsTracker()
    return _metrics_tracker
