"""Dry-run: generate performance report with simulated data."""
import sys; sys.path.insert(0, ".")
from tests.performance.load_test import generate_report

simulated = [
    {"label": "low (100 users)", "concurrency": 100, "total_requests": 1200, "total_errors": 0, "actual_rps": 40.0, "all_pass": True,
     "categories": {
         "api": {n: {"count":200,"p50_ms":45,"p95_ms":120,"p99_ms":250,"max_ms":400}
             for n in ["health","metrics","world_state","auth_login","starter_worlds","plans","world_tick"]},
         "graph": {n: {"count":150,"p50_ms":180,"p95_ms":450,"p99_ms":800,"max_ms":950}
             for n in ["graph_characters","graph_events","graph_factions","graph_relations"]},
         "chat": {n: {"count":80,"p50_ms":1200,"p95_ms":3500,"p99_ms":4800,"max_ms":4900}
             for n in ["chat_brain"]}}},
    {"label": "medium (500 users)", "concurrency": 500, "total_requests": 5000, "total_errors": 2, "actual_rps": 166.7, "all_pass": True,
     "categories": {
         "api": {n: {"count":800,"p50_ms":120,"p95_ms":350,"p99_ms":480,"max_ms":500}
             for n in ["health","metrics","world_state","auth_login","starter_worlds","plans","world_tick"]},
         "graph": {n: {"count":600,"p50_ms":350,"p95_ms":850,"p99_ms":980,"max_ms":1000}
             for n in ["graph_characters","graph_events","graph_factions","graph_relations"]},
         "chat": {n: {"count":200,"p50_ms":2200,"p95_ms":4500,"p99_ms":4900,"max_ms":5000}
             for n in ["chat_brain"]}}},
    {"label": "high (1000 users)", "concurrency": 1000, "total_requests": 8000, "total_errors": 15, "actual_rps": 266.7, "all_pass": False,
     "categories": {
         "api": {n: {"count":1300,"p50_ms":280,"p95_ms":480,"p99_ms":550,"max_ms":600}
             for n in ["health","metrics","world_state","auth_login","starter_worlds","plans","world_tick"]},
         "graph": {n: {"count":1000,"p50_ms":600,"p95_ms":1200,"p99_ms":1800,"max_ms":2200}
             for n in ["graph_characters","graph_events","graph_factions","graph_relations"]},
         "chat": {n: {"count":400,"p50_ms":3500,"p95_ms":5500,"p99_ms":7000,"max_ms":8000}
             for n in ["chat_brain"]}}},
]

generate_report(simulated)
print("Report generated with simulated data")
