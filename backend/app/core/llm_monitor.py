"""LLM Monitor — token tracking, cost estimation, usage analytics."""
import os, time, json, logging
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)

# Cost per 1K tokens (USD) — approximate for common models
MODEL_COST_PER_1K = {
    "gpt-4o": {"input": 0.0025, "output": 0.0100},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.00060},
    "gpt-4": {"input": 0.03, "output": 0.06},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "claude-3-opus": {"input": 0.015, "output": 0.075},
    "claude-3-sonnet": {"input": 0.003, "output": 0.015},
    "deepseek-chat": {"input": 0.00014, "output": 0.00028},
}

DEFAULT_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")


class LLMMonitor:
    """Tracks LLM token usage and computes costs."""

    def __init__(self):
        self._calls: list[dict] = []
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._total_cost = 0.0
        self._call_count = 0
        self._error_count = 0
        self._latencies: list[float] = []

    def record_call(
        self,
        model: str = "",
        input_tokens: int = 0,
        output_tokens: int = 0,
        latency_ms: float = 0.0,
        endpoint: str = "chat",
        success: bool = True,
        cached: bool = False,
    ):
        """Record an LLM API call."""
        model = model or DEFAULT_MODEL
        cost_table = MODEL_COST_PER_1K.get(model, {"input": 0.001, "output": 0.002})
        input_cost = (input_tokens / 1000) * cost_table["input"]
        output_cost = (output_tokens / 1000) * cost_table["output"]
        call_cost = input_cost + output_cost

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "cost": round(call_cost, 6),
            "latency_ms": round(latency_ms, 2),
            "endpoint": endpoint,
            "success": success,
            "cached": cached,
        }
        self._calls.append(record)
        self._total_input_tokens += input_tokens
        self._total_output_tokens += output_tokens
        self._total_cost += call_cost
        self._call_count += 1
        if not success:
            self._error_count += 1
        if latency_ms > 0:
            self._latencies.append(latency_ms)

        if self._call_count % 100 == 0:
            logger.info(
                "LLM usage: %d calls, %.1fK tokens, $%.4f total",
                self._call_count,
                (self._total_input_tokens + self._total_output_tokens) / 1000,
                self._total_cost,
            )

    def get_stats(self) -> dict:
        """Get aggregate LLM usage statistics."""
        avg_latency = (
            round(sum(self._latencies) / len(self._latencies), 2)
            if self._latencies
            else 0.0
        )
        sorted_lat = sorted(self._latencies)
        p95_lat = sorted_lat[int(len(sorted_lat) * 0.95)] if sorted_lat else 0.0
        p99_lat = sorted_lat[int(len(sorted_lat) * 0.99)] if sorted_lat else 0.0

        # Per-model breakdown
        model_stats = defaultdict(lambda: {"calls": 0, "tokens": 0, "cost": 0.0})
        for rec in self._calls[-1000:]:
            m = rec["model"]
            model_stats[m]["calls"] += 1
            model_stats[m]["tokens"] += rec["total_tokens"]
            model_stats[m]["cost"] += rec["cost"]

        return {
            "total_calls": self._call_count,
            "total_input_tokens": self._total_input_tokens,
            "total_output_tokens": self._total_output_tokens,
            "total_tokens": self._total_input_tokens + self._total_output_tokens,
            "total_cost_usd": round(self._total_cost, 6),
            "error_count": self._error_count,
            "error_rate_percent": round(
                self._error_count / max(self._call_count, 1) * 100, 2
            ),
            "latency": {
                "avg_ms": avg_latency,
                "p95_ms": round(p95_lat, 2),
                "p99_ms": round(p99_lat, 2),
                "samples": len(self._latencies),
            },
            "models": dict(model_stats),
            "recent_calls": self._calls[-50:],
        }

    def get_cost_projection(self, days: int = 30) -> dict:
        """Estimate monthly cost based on current usage rate."""
        if self._call_count == 0:
            return {"projected_monthly_cost": 0.0, "daily_avg_cost": 0.0}
        runtime_hours = max(
            (time.time() - self._start_time) / 3600 if hasattr(self, "_start_time") else 1,
            0.01,
        )
        daily_cost = self._total_cost / max(runtime_hours / 24, 1)
        return {
            "daily_avg_cost_usd": round(daily_cost, 4),
            "projected_monthly_cost_usd": round(daily_cost * days, 4),
            "projected_annual_cost_usd": round(daily_cost * 365, 4),
        }

    def get_recent_log(self, limit: int = 20) -> list[dict]:
        return self._calls[-limit:]


# Singleton
llm_monitor = LLMMonitor()
llm_monitor._start_time = time.time()


def wrap_llm_call(func):
    """Decorator: wrap an LLM-calling function to auto-track usage."""
    import functools

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.monotonic()
        try:
            result = func(*args, **kwargs)
            latency = (time.monotonic() - start) * 1000
            # Estimate tokens from input/output length
            prompt = kwargs.get("prompt", str(args[0] if args else ""))
            response = result if isinstance(result, str) else str(result)
            input_tokens = max(1, len(prompt) // 4)
            output_tokens = max(1, len(response) // 4)
            llm_monitor.record_call(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency,
                success=True,
            )
            return result
        except Exception as e:
            latency = (time.monotonic() - start) * 1000
            llm_monitor.record_call(latency_ms=latency, success=False)
            raise

    return wrapper
