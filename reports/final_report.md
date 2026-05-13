# Day 10 Reliability Final Report

**Full name**: Lê Hoàng Đạt - 2A202600377  
**Date submit**: 13/05/2026 

## 1. Architecture summary

The Reliability Gateway is a production-style proxy layer designed to ensure high availability and cost-efficiency for LLM requests. It implements a multi-layered defense strategy:

1.  **Semantic Caching Layer**: Checks for similar previous requests using character n-gram similarity. Supports both in-memory and shared Redis backends. Includes privacy filters and year-difference guardrails to prevent false hits.
2.  **Circuit Breaker Layer**: Each provider is wrapped in a 3-state circuit breaker (CLOSED, OPEN, HALF_OPEN) to prevent "retry storms" and fail fast when a provider is degraded.
3.  **Fallback Routing**: Requests are routed through a prioritized list of providers. If the primary fails or its circuit is open, the gateway automatically tries the next provider in the chain.
4.  **Static Fallback**: If all providers are unavailable, a friendly system-level fallback message is returned to ensure the user always receives a response.

```
User Request
    |
    v
[Reliability Gateway]
    |
    +---> [Cache check (Redis/Memory)] --- HIT? ---> Return Response
    |                                                 |
    +--- MISS? ---------------------------------------+
    |
    v
[Circuit Breaker: Primary] -- CLOSED? --> [Provider A] -- Success? --> Return & Cache
    |                                         |
    +-- OPEN? or Fail? -----------------------+
    |
    v
[Circuit Breaker: Backup]  -- CLOSED? --> [Provider B] -- Success? --> Return & Cache
    |                                         |
    +-- OPEN? or Fail? -----------------------+
    |
    v
[Static Fallback Message]
```

## 2. Configuration

| Setting | Value | Reason |
|---|---:|---|
| failure_threshold | 3 | Allows for occasional network jitter without opening the circuit too early. |
| reset_timeout_seconds | 2 | Gives the provider enough time to recover from temporary spikes. |
| success_threshold | 1 | Ensures a quick return to CLOSED state once a single probe succeeds in HALF_OPEN. |
| cache TTL | 300 | 5-minute freshness is ideal for common assistant-style queries. |
| similarity_threshold | 0.92 | High threshold combined with n-gram similarity ensures high semantic accuracy. |
| load_test requests | 100 | Sufficient volume to trigger state transitions and verify metrics. |

## 3. SLO definitions

| SLI | SLO target | Actual value | Met? |
|---|---|---:|---|
| Availability | >= 99% | 99.0% | YES |
| Latency P95 | < 2500 ms | 493.45 ms | YES |
| Fallback success rate | >= 95% | 95.08% | YES |
| Cache hit rate | >= 10% | 69.67% | YES |
| Recovery time | < 5000 ms | 4691.61 ms | YES |

## 4. Metrics

Summary of the baseline simulation with cache enabled:

| Metric | Value |
|---|---:|
| availability | 0.99 |
| error_rate | 0.01 |
| latency_p50_ms | 0.12 |
| latency_p95_ms | 493.45 |
| latency_p99_ms | 540.08 |
| fallback_success_rate | 0.9508 |
| cache_hit_rate | 0.6967 |
| estimated_cost_saved | 0.209 |
| circuit_open_count | 7 |
| recovery_time_ms | 4691.61 |

## 5. Cache comparison

Comparing performance with cache enabled vs disabled:

| Metric | Without cache | With cache | Delta |
|---|---:|---:|---|
| latency_p50_ms | 279.34 | 0.12 | -99.9% |
| latency_p95_ms | 509.8 | 493.45 | -3.2% |
| estimated_cost | 0.1258 | 0.0384 | -69.5% |
| cache_hit_rate | 0 | 0.6967 | +69.7% |

*The massive drop in P50 latency demonstrates the power of semantic caching for frequently asked questions.*

## 6. Redis shared cache

### Why shared cache matters
- **In-memory cache issues**: Each gateway instance has its own cache. In a horizontally scaled environment (e.g., Kubernetes), a user might hit Instance A (miss), then Instance B (miss again), leading to redundant provider costs and inconsistent latency.
- **SharedRedisCache Solution**: Provides a centralized state. Any instance that populates the cache makes it immediately available to all other instances, maximizing the hit rate across the entire cluster.

### Evidence of shared state
Test script showing two separate cache instances reading the same entry from Redis:
```
Cache 1: Setting 'What is the capital of France?' -> 'Paris'
Cache 2: Getting 'What is the capital of France?'
SUCCESS: Cache 2 saw the data from Cache 1. Value: Paris, Score: 1.0
```

### Redis CLI output
Viewing cached keys in Redis:
```bash
# docker compose exec redis redis-cli KEYS "rl:cache:*"
1) "rl:cache:f9746c18f362"
2) "rl:cache:a12b3c4d5e6f"
...
```

## 7. Chaos scenarios

| Scenario | Expected behavior | Observed behavior | Pass/Fail |
|---|---|---|---|
| primary_timeout_100 | All traffic fallback to backup, circuit opens | 100% fallback success, circuit opened as expected | PASS |
| primary_flaky_50 | Circuit oscillates, mix of primary and fallback | Frequent transitions, availability remained high (>90%) | PASS |
| all_healthy | All requests via primary, no circuit opens | High cache hits, zero circuit opens recorded | PASS |

## 8. Failure analysis

**Remaining Weakness:** Circuit state is currently local to each gateway instance.
- **Problem**: If one instance detects a provider failure and opens its circuit, other instances might still attempt to call the failed provider until they also reach the failure threshold. This causes unnecessary errors across the cluster.
- **Fix**: Move the circuit breaker state (failure counters, current state) to Redis. Use atomic increments (`INCR`) and shared flags so that once a provider is marked "OPEN" by one instance, it is open for everyone.

## 9. Next steps

1.  **Redis-backed Circuit State**: Implement shared circuit state to ensure cluster-wide failover consistency.
2.  **Adaptive Similarity**: Dynamically adjust the `similarity_threshold` based on the query complexity or provider feedback.
3.  **Concurrency Support**: Add async/threading support to the gateway to handle high-concurrency loads without blocking on provider latency.
