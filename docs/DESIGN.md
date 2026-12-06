# System design

## Goal and scope
Inspired by AlphaEvolve, the system optimizes executable declarative bin-packing algorithms and agent-harness portfolios under fixed constraints. The first research domain is resource packing, relevant to cloud placement and scheduling but not a TPU scheduler. A candidate is a content-addressed algorithm specification (ordering, placement heuristic and bounded weights) plus a harness (portfolio and worker count). The trusted runtime interprets these values; it never executes generated source code. Each run uses the active version as baseline.

## Data flow
Operator starts bounded experiment with independent training and holdout seeds. Training generator creates multiple input distributions; local mutation, crossover and optional Gemini structured proposals produce a finite candidate population. A cache avoids repeated training evaluations by content hash. Elite selection minimizes invalidity, bin count and deterministic work. Only one train-selected finalist reaches the holdout. Evaluation checks every item index exactly once and every bin capacity. The promotion gate requires no per-task bin-count regression, strict total objective improvement, and bounded aggregate work. Wall-clock latency is logged but not used as a deterministic gate. A paired bootstrap interval is descriptive, not proof of external generalization.

## Harness evolution
Portfolio alternatives are fixed trusted algorithms, optionally executed using bounded threads; verifier checks each output and the selector chooses bins then work. Total work includes all branches. The candidate schema can change order, placement, weights, portfolio and concurrency, but cannot change verifier, selector or resource boundary. Threads may not provide CPU speedups in Python; no performance claim. This is a limited executable harness search, not general multi-agent reasoning or model retraining.

## Control plane
SQLite WAL stores candidates, parent lineage, runs, consumed holdout fingerprints, active pointer and transition events. One transaction protects promotion CAS and rollback. CLI uses human approval explicitly; API has no promotion endpoint. Registry can be read as a bounded lineage neighborhood. A generation becomes a parent for later runs only after approval. No automatic deployment. The same seed cannot be re-evaluated as holdout in one registry. A truly private external dataset and separate evaluator authority are still needed.

## Resource bounds and scaling
Tasks at most 512 items, capacity at most 10,000; generated tasks 32–96 items. Evaluation budgets: 12 generations, 24 population, 64 cases per split, eight model calls. Every algorithm is a finite loop over at most item count bins. No arbitrary code execution; constrained policies are the isolation mechanism. Serving container uses one process, max 16 concurrent ASGI tasks and non-root identity. Reverse proxy must cap request bodies and rate. SQLite is one-node state; distributed experiment execution, transactional queue, GKE deployment and workload isolation need further engineering. Use separate trusted workers and append-only artifact storage for scale.

## Metrics and experiments
Bins, theoretical lower bound, deterministic placement checks, median wall latency, correctness, paired difference and bootstrap interval. Training metrics visible to proposer; holdout results logged after selection. Model call count bounded and failures recorded; model token/cost telemetry and live Gemini evaluation are pending. No real algorithm breakthrough or superior inference performance claimed. Compare with first-fit decreasing, best-fit decreasing, exact solvers for small cases and external workloads before publication.

## Failure handling
Malformed model outputs are rejected; candidate search continues without privileged capabilities. Invalid evaluation fails the gate; stale active revision prevents promotion. Holdout consumption is durable even if run aborts. Registry is trusted, protected state; crash mid-run may consume a holdout but never promote. Operator can roll back the active pointer. Backup with SQLite backup API and restore offline. No auto rollback on live service errors; serving verifies each result and fails closed.

## Advanced modules
See [advanced design](ADVANCED.md) for the multi-domain algorithms, bounded Gemini solver/reviewer policy search, separate agent policy registry, semantic graph memory, adversarial curriculum, Ray training backend, TPU topology simulation, and live validation paths. Existing trust boundaries remain in force.
