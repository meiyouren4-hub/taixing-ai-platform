# Taixing AI Platform — Performance Test Report

**Generated:** 2026-06-14 03:14:35 UTC
**Test Duration:** 30s per concurrency level
**Base URL:** `http://localhost:8000`

---

## Summary

| Concurrency | Total Requests | Errors | Actual RPS | All Targets Met |
|------------:|---------------:|-------:|-----------:|:---------------:|
| low (100 users) |             35 |      0 |        1.2 | :x: |
| medium (500 users) |             35 |      0 |        1.2 | :x: |
| high (1000 users) |             35 |      0 |        1.2 | :x: |

**Overall Result:** SOME TARGETS NOT MET

---

## API Endpoints (Target: p95 < 500ms)

| Endpoint | Concurrency | Count | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Status |
|----------|------------:|------:|---------:|---------:|---------:|---------:|:------:|
|                       health |        100 |     5 | 130607.41 | 133018.68 | 133018.68 | 133018.68 | :x: |
|                      metrics |        100 |     3 | 124985.07 | 126338.52 | 126338.52 | 126338.52 | :x: |
|                  world_state |        100 |     4 | 121284.04 | 122458.85 | 122458.85 | 122458.85 | :x: |
|                   auth_login |        100 |     2 | 117735.62 | 117735.62 | 117735.62 | 117735.62 | :x: |
|               starter_worlds |        100 |     3 | 114162.61 | 115353.29 | 115353.29 | 115353.29 | :x: |
|                        plans |        100 |     3 | 110677.12 | 111868.00 | 111868.00 | 111868.00 | :x: |
|                   world_tick |        100 |     1 | 89659.30 | 89659.30 | 89659.30 | 89659.30 | :x: |
|                       health |        500 |     5 | 682753.08 | 685076.59 | 685076.59 | 685076.59 | :x: |
|                      metrics |        500 |     3 | 678132.44 | 679298.30 | 679298.30 | 679298.30 | :x: |
|                  world_state |        500 |     4 | 674683.55 | 675849.96 | 675849.96 | 675849.96 | :x: |
|                   auth_login |        500 |     2 | 671097.46 | 671097.46 | 671097.46 | 671097.46 | :x: |
|               starter_worlds |        500 |     3 | 667646.28 | 668831.36 | 668831.36 | 668831.36 | :x: |
|                        plans |        500 |     3 | 663993.09 | 665214.37 | 665214.37 | 665214.37 | :x: |
|                   world_tick |        500 |     1 | 644926.75 | 644926.75 | 644926.75 | 644926.75 | :x: |
|                       health |       1000 |     5 | 1399188.92 | 1401754.27 | 1401754.27 | 1401754.27 | :x: |
|                      metrics |       1000 |     3 | 1394060.02 | 1395353.31 | 1395353.31 | 1395353.31 | :x: |
|                  world_state |       1000 |     4 | 1389649.88 | 1391055.49 | 1391055.49 | 1391055.49 | :x: |
|                   auth_login |       1000 |     2 | 1385566.43 | 1385566.43 | 1385566.43 | 1385566.43 | :x: |
|               starter_worlds |       1000 |     3 | 1381427.25 | 1382857.97 | 1382857.97 | 1382857.97 | :x: |
|                        plans |       1000 |     3 | 1377505.26 | 1378697.58 | 1378697.58 | 1378697.58 | :x: |
|                   world_tick |       1000 |     1 | 1357747.55 | 1357747.55 | 1357747.55 | 1357747.55 | :x: |

## Graph Queries (Target: p95 < 1s)

| Endpoint | Concurrency | Count | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Status |
|----------|------------:|------:|---------:|---------:|---------:|---------:|:------:|
|             graph_characters |        100 |     4 | 107175.17 | 108323.29 | 108323.29 | 108323.29 | :x: |
|                 graph_events |        100 |     3 | 102425.03 | 103648.97 | 103648.97 | 103648.97 | :x: |
|               graph_factions |        100 |     3 | 97969.01 | 99924.05 | 99924.05 | 99924.05 | :x: |
|              graph_relations |        100 |     2 | 95271.28 | 95271.28 | 95271.28 | 95271.28 | :x: |
|             graph_characters |        500 |     4 | 660532.99 | 661670.35 | 661670.35 | 661670.35 | :x: |
|                 graph_events |        500 |     3 | 655757.69 | 657000.62 | 657000.62 | 657000.62 | :x: |
|               graph_factions |        500 |     3 | 651969.73 | 653130.52 | 653130.52 | 653130.52 | :x: |
|              graph_relations |        500 |     2 | 649567.31 | 649567.31 | 649567.31 | 649567.31 | :x: |
|             graph_characters |       1000 |     4 | 1373452.88 | 1374792.78 | 1374792.78 | 1374792.78 | :x: |
|                 graph_events |       1000 |     3 | 1368652.08 | 1369830.76 | 1369830.76 | 1369830.76 | :x: |
|               graph_factions |       1000 |     3 | 1365101.62 | 1366211.37 | 1366211.37 | 1366211.37 | :x: |
|              graph_relations |       1000 |     2 | 1362811.52 | 1362811.52 | 1362811.52 | 1362811.52 | :x: |

## Chat Responses (Target: p95 < 5s)

| Endpoint | Concurrency | Count | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Status |
|----------|------------:|------:|---------:|---------:|---------:|---------:|:------:|
|                   chat_brain |        100 |     2 | 92369.57 | 92369.57 | 92369.57 | 92369.57 | :x: |
|                   chat_brain |        500 |     2 | 647278.73 | 647278.73 | 647278.73 | 647278.73 | :x: |
|                   chat_brain |       1000 |     2 | 1360498.02 | 1360498.02 | 1360498.02 | 1360498.02 | :x: |

---

## Test Configuration

- **Base URL:** `http://localhost:8000`
- **Duration per level:** 30s
- **Warmup per level:** 5s
- **Concurrency levels:** low (100 users), medium (500 users), high (1000 users)
- **HTTP client:** httpx (async)
- **Date:** 2026-06-14 03:14:35 UTC

## Recommendations

Based on the test results above:

1. **If all targets met** — The system is ready for production at the tested load levels.
2. **If graph queries exceed 1s** — Consider adding Neo4j query profiling and connection pooling.
3. **If chat responses exceed 5s** — Consider adding streaming responses and LLM response caching.
4. **If general API endpoints exceed 500ms** — Check for N+1 queries and add DB connection pooling.
5. **Run these tests against a staging environment** with production-like data volume for accurate results.