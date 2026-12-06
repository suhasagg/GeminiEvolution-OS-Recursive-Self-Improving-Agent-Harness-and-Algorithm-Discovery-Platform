
# GeminiEvolution OS

**Recursive Self-Improving Agent Harness and Algorithm Discovery Platform**

![Serving architecture and trusted verification](docs/images/architecture.svg)

Independent, AlphaEvolve-inspired research platform for bounded evolutionary search, declarative agent-harness optimization and verifiable algorithm discovery using optional Gemini proposals. Not affiliated with Google or Google DeepMind.

> This is a production-oriented reference implementation, not a certified production deployment or a replication of AlphaEvolve. No live Gemini calls, external benchmark wins, model-weight improvement or Google endorsement are claimed. The first executable domain is bin packing; it is not a general autonomous programming or TPU optimization system.

## Vision

Agent systems often use a fixed planning and execution harness even when workload characteristics change. GeminiEvolution OS makes the harness itself a versioned, measurable optimization target. A bounded search generates candidate algorithm policies, scores them on training workloads and submits one finalist to a separate holdout gate. A human operator can approve a passing candidate as the next active baseline. Subsequent experiments start from that version.

This is recursive improvement at the **policy and algorithm configuration layer**. The evaluator and security boundary remain fixed, and neither model weights nor privileged source code is rewritten.

## Contents
- [Architecture](#architecture)
- [Implemented capabilities](#implemented-capabilities)
- [Evolution engine](#evolution-engine)
- [Agent harness](#agent-harness)
- [Independent evaluation](#independent-evaluation)
- [Quick start](#quick-start)
- [Gemini and ADK](#gemini-and-adk)
- [Registry and operations](#registry-and-operations)
- [API](#api)
- [Deployment](#deployment)
- [Advanced research modules](#advanced-research-modules)
- [Animated graphics](#animated-graphics)
- [Roadmap](#roadmap)

## Architecture

![Experiment data flow and held-out selection](docs/images/dataflow.svg)

The serving data plane executes only the approved candidate. The experimentation control plane is a separate operator CLI. Candidate specs are content-addressed JSON with fixed enums, integer weights and bounded portfolio settings. No generated code is executed. The model proposer receives a parent specification and training aggregate, not the holdout set. All candidate results pass through trusted verifiers.

![Separated proposer, worker, evaluator and operator roles](docs/images/multiagent.svg)

The role separation is architectural. Optional Gemini is the proposer, solver workers are deterministic trusted code, and an independent logical evaluator scores the output; these are not multiple autonomous LLM agents. See [detailed system design](docs/DESIGN.md).

## Implemented capabilities

| Feature | Status |
| --- | --- |
| Evolutionary algorithm search | Executable mutation, crossover, elite selection |
| Recursive policy improvement | Repeat experiments from approved active revision |
| Agent harness optimization | Portfolio size, bounded parallelism, verified selection |
| Gemini model integration | Optional structured JSON proposer using Google GenAI SDK; live call unverified |
| Independent evaluation | Separate synthetic train/holdout seeds and one finalist |
| Correctness checking | Every item exactly once, capacity constraints |
| Cost-aware selection | Deterministic work count and bin count |
| Research memory | Persistent lineage graph and run reports |
| Policy registry | Content hash, SQLite WAL, transaction-protected active pointer |
| Promotion and rollback | Explicit operator actions with revision checks |
| Google ADK integration | Optional tool adapter for approved solver |
| Serving | FastAPI, bearer token, read and solve endpoints |
| Deployment | Non-root Docker and single-replica Kubernetes sample |
| CI | Tests, synthetic experiment and container build workflow |
| Additional algorithm domains | Verified scheduling and shortest-path research reports; no arbitrary generated source-code execution |
| LLM harness evolution / self-play | Bounded solver/reviewer roles, model and prompt search; adversarial synthetic curriculum |
| Semantic research memory / KV-aware context | Hybrid bounded graph retrieval, skill records, stable prefixes, usage telemetry |
| Ray / TPU experiments | Optional Ray training backend; topology simulator only; actual TPU/GKE validation pending |
| Live Gemini benchmark / real workload performance | Pending verification |

## Evolution engine

![Recursive improvement cycle with approval](docs/images/loop.svg)

![Evolutionary mutation, crossover and selection](docs/images/alphaevolve.svg)

Each generation begins from a finite population. Mutation changes one bounded attribute; crossover mixes compatible parents; duplicate candidate hashes reuse cached training evaluation. Elite selection optimizes valid results, then total bins, then total placement checks. A single finalist is chosen by training objective, evaluated on holdout, and recorded. Candidate search has no source-writing, shell, external tool, credential or deployment authority.

### Search space

| Parameter | Allowed values |
| --- | --- |
| Item ordering | Input, descending, ascending |
| Placement | First fit, best fit, worst fit, weighted |
| Weighted features | Item size, remaining capacity, used capacity, index, exact fit |
| Weights | Five integers, each -8 to 8 |
| Portfolio | 1–4 trusted alternatives |
| Parallelism | 1–4 workers |
| Verify | Must remain true |
| Selector | Fixed bins-then-work |
 
![Resource budgets for search and model calls](docs/images/budget.svg)

Limits: at most 12 generations, population 24, 64 tasks per split and eight model calls. Python threads are used for local portfolio experiments; CPU scalability is not asserted.

## Agent harness

![Bounded portfolio and verification](docs/images/harness.svg)

The trusted harness executes the selected algorithm plus up to three fixed alternatives. Each result must pass verification; the winner minimizes bin count and work. Total work charges all attempted branches. The policy can adapt portfolio and concurrency but cannot change verifier, evaluator or selector logic.

### Algorithm discovery domain

![Bin-packing domain and constraints](docs/images/domain.svg)

For a task of integer sizes and fixed capacity, return bins of item indices such that every item appears exactly once and capacity is never exceeded. The domain models a small resource-allocation problem relevant to cloud placement. The theoretical volume lower bound is reported; optimality is not guaranteed. Synthetic cases include uniform, medium-heavy, mixed large-small and structured distributions.

## Independent evaluation

![Separate training and holdout evaluation](docs/images/train.svg)

Training and holdout seeds differ. A durable fingerprint reserves each holdout seed before search so the same registry cannot reuse it. The generator is public: true independent generalization needs secret evaluator custody and external tasks. The system does not expose holdout tasks to Gemini. Only one train-selected finalist is evaluated against the baseline on holdout.

![Strict promotion gate](docs/images/gate.svg)

Eligibility requires valid complete outputs, paired identical task IDs, no increase in bins on any held-out task, strict aggregate objective improvement and aggregate work no more than 1.25 times baseline. A passing result is not automatically promoted; an operator reviews it.

![Evaluation metrics and paired uncertainty](docs/images/metrics.svg)

Metrics: bin count, lower bound, deterministic placement checks, median observed wall latency and paired bootstrap descriptive interval for bins saved. No measured performance numbers are inserted here. No wall-latency improvement is inferred from work counts.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
geminievolution --db evolution.db evolve --generations 4 --population 8 --tasks 24
geminievolution --db evolution.db status
```

A random holdout seed is generated unless supplied. For repeatable research use a trusted independent seed and a new registry or non-reused holdout. Review results/run.json, including gate reason, baseline, candidate, training trace and paired score. Promotion requires a passed report and expected active hash:

```bash
geminievolution --db evolution.db promote --run RUN_ID --expected BASELINE_HASH
geminievolution --db evolution.db rollback --expected ACTIVE_HASH
```

Repeated runs start from the current active policy. A failed run leaves the active version unchanged.

## Gemini and ADK

![Gemini structured candidate proposal](docs/images/gemini.svg)

The provider adapter uses Google GenAI SDK structured output with explicit JSON schema and strict local validation. Set the model ID available in your account; no assumed unreleased model identifier is hardcoded. The proposer receives training aggregates only. Never commit credentials.

```bash
pip install -e '.[google,adk]'
export GEMINI_API_KEY=YOUR_SECRET
export GEMINI_MODEL=YOUR_ENABLED_MODEL_ID
geminievolution --db evolution.db evolve --gemini --generations 4 --population 8
```

Provider errors are counted and the deterministic local search continues. This adapter has not been live-tested; verify installed SDK and model schema support. The runtime does not accept arbitrary model-generated code.

![Google ADK approved solver tool](docs/images/adk.svg)

The optional adapter exposes a Google ADK Agent factory with pack_items tool, returning verified item-index bins and revision. It has no experiment or promotion tool. Example:

```python
from geminievolution.adk_agent import create_agent
agent = create_agent()
```

Configure an ADK runner separately. This is a tool integration, not a deployed multi-agent fleet.

## Registry and operations

![Versioned policy registry and promotion transaction](docs/images/registry.svg)

SQLite stores content-addressed candidates, parent edges, run reports, consumed holdout fingerprints, active pointer and audit events. Promotion compares the expected active revision with the actual active revision in one transaction. Reports must have passed the gate and been evaluated against that active baseline. The operator approves using trusted CLI access.

![Atomic rollback to prior revision](docs/images/rollback.svg)

Rollback requires an expected active revision and restores a previous promotion's old revision. The rollback is explicit, not an automated incident controller.

![Persistent candidate lineage graph](docs/images/memory.svg)

The lineage module returns a bounded read-only candidate neighborhood. This is graph-structured research provenance, not semantic GraphRAG or a distributed knowledge database.

![Failure and rejection handling](docs/images/failure.svg)

A consumed holdout remains consumed after failure. Invalid candidates and stale approvals cannot promote. The service verifies each solution. Protect the registry volume; trusted operators can change code or state outside these APIs.

## API

Start the serving process:

```bash
export API_TOKEN=replace-with-a-random-secret-at-least-32-chars
export STATE_DB=./evolution.db
uvicorn geminievolution.api:app --host 127.0.0.1 --port 8080 --limit-concurrency 16
curl -fsS http://127.0.0.1:8080/v1/solve \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"capacity":10,"items":[6,4,7,3,5,5]}'
```

| Endpoint | Purpose |
| --- | --- |
| GET /healthz | Liveness |
| GET /v1/status | Active hash and recent reports |
| GET /v1/runs/{run} | Experiment report |
| POST /v1/solve | Verified packing with approved revision |

Except health, all require bearer authentication. Solve returns revision, item-index bins, count and work. The serving API does not expose evolution, approval or rollback.

## Deployment

![Single replica, persistent registry and external TLS ingress](docs/images/deployment.svg)

```bash
docker build -t geminievolution:local .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 -v evolution-state:/state geminievolution:local
```

Create secrets and supply a reachable image before using deploy/kubernetes.yaml. The sample uses non-root identity, read-only root filesystem, one replica, PVC and resource limits. Ingress TLS, rate limits and request body limits are external requirements. An optional Ray training backend is implemented; real multi-node/GKE deployment remains unverified. See [operations](docs/OPERATIONS.md).

![Candidate schema, trusted runtime and operator boundary](docs/images/security.svg)

No source-code self-modification, model-weight training, arbitrary execution or permission escalation is supported. Model output is constrained to declarative values. The evaluator cannot be modified by candidates. See [security policy](SECURITY.md).

## Repository layout

```text
geminievolution/
  spec.py          immutable candidate schema
  domain.py        packing solvers and verifier
  evaluator.py     evaluation and promotion gate
  evolution.py     finite search and holdout lease
  provider.py      optional Gemini structured proposals
  registry.py      versioned state and audit transitions
  memory.py        bounded lineage neighborhood
  adk_agent.py     optional Google ADK tool
  api.py           serving API
  cli.py           operator actions
tests/             unit and SVG checks
docs/              design, operations, static and animated diagrams
deploy/            Kubernetes sample
.github/workflows/ CI and synthetic evaluation
```

## Advanced research modules

[Detailed advanced system design](docs/ADVANCED.md) explains the scope, evaluator boundaries and execution paths. The modules extend the original bin-packing platform without granting candidate policies infrastructure or deployment rights.

### Multi-domain algorithm discovery

![Multi-domain algorithm discovery](docs/images/multi-domain.svg)

The scheduling domain compares verified makespan across ordering and placement policies, with a limited exact oracle. The graph domain compares Dijkstra implementations against Bellman-Ford. Search selects on training cases and evaluates a single finalist per domain on a separate synthetic holdout. Reports are not auto-deployed.

### Model and agent harness co-optimization

![Agent model and harness co-optimization](docs/images/agent-coevolution.svg)

An allowlisted set of Gemini model IDs, prompt styles and a bounded solver/reviewer portfolio can be compared. The verifier rejects incorrect bin assignments independently of the LLM reviewer. The separate agent registry records consumed holdouts and approved policy versions; future runs start from the approved policy. This is model selection and harness optimization, not model-weight training.

### Self-play and adversarial curriculum

![Adversarial self-play](docs/images/selfplay.svg)

Trusted generators select difficult packing instances, accumulate a curriculum, and compare bounded policy mutations. Improvement on the curriculum is not a held-out result.

### Semantic research memory and skill acquisition

![Semantic research graph](docs/images/semantic-memory.svg)

Source-attributed research notes, optional embeddings and typed edges support hybrid retrieval with bounded graph expansion. Skill records contain validated declarative policies and supporting evidence IDs; new skills are unapproved until reviewed. The memory scans a bounded set of recent notes, not a production vector index.

### Evolutionary prompt and context optimization

![Prompt and context optimization](docs/images/prompt-cache.svg)

Prompt styles participate in the policy search. The context packer has a deterministic prefix hash, evidence deduplication and conservative content-unit budget. Gemini usage telemetry exposes cached token counts when available. Byte counts are not provider token counts; no cache-hit or cost reduction is claimed.

### Distributed Ray experiments

![Distributed training fan-out](docs/images/ray-execution.svg)

Ray executes fixed trusted candidate evaluators; the holdout gate remains local. A bounded training batch, timeout and cancellation constrain fan-out. Use only a trusted Ray cluster. A local Ray workflow is supplied, not a verified multi-node deployment.

### TPU-inspired optimization

![Synthetic TPU topology placement](docs/images/tpu-placement.svg)

The mesh simulator evaluates compact versus spread placement under chip memory and overlap constraints. Manhattan distance is a synthetic communication proxy, not actual TPU runtime latency or scheduling integration.

### Advanced commands

```bash
pip install -e '.[dev,google,adk,ray]'
geminievolution-advanced domains
geminievolution-advanced selfplay
geminievolution-advanced memory
geminievolution-advanced distributed --backend local
geminievolution-advanced tpu
geminievolution --db evolution.db evolve --backend ray
# Optional paid Gemini calls: explicitly configure an authorized model and key.
geminievolution-advanced agents --models "$GEMINI_MODEL" --tasks 3 --calls 96
geminievolution-advanced agent-status --initial-model "$GEMINI_MODEL"
# After reviewing an eligible report:
geminievolution-advanced agent-promote --initial-model "$GEMINI_MODEL" --run RUN_ID --expected BASELINE_HASH
geminievolution-advanced agent-rollback --initial-model "$GEMINI_MODEL" --expected ACTIVE_HASH
```

### Validation and deployment evidence

![Live validation workflow](docs/images/live-validation.svg)

```bash
pytest -q
# Explicit provider cost and credentials required:
python scripts/live_google.py
# Only against your authorized running service:
python scripts/load_test.py --confirm-authorized-target --requests 100 --workers 4
```

The manual live workflow tests a real Gemini proposal and verified packing response, constructs ADK and tests the local trusted tool. A full ADK model conversation, real TPU/GKE deployment, external workload evaluation, distributed-cluster verification and production load results remain pending. See [Actions](../../actions) for actual workflow results.

## Animated graphics

These local SVGs have explicit dimensions, readable static labels, native animation, no JavaScript and no external assets. Playback depends on GitHub/browser support.

### Animated architecture

![Animated architecture](docs/animations/architecture.svg)

### Animated loop

![Animated loop](docs/animations/loop.svg)

### Animated alphaevolve

![Animated alphaevolve](docs/animations/alphaevolve.svg)

### Animated harness

![Animated harness](docs/animations/harness.svg)

### Animated gate

![Animated gate](docs/animations/gate.svg)

### Animated registry

![Animated registry](docs/animations/registry.svg)

### Animated gemini

![Animated gemini](docs/animations/gemini.svg)

### Animated rollback

![Animated rollback](docs/animations/rollback.svg)

### Animated agent coevolution

![Animated agent-coevolution](docs/animations/agent-coevolution.svg)

### Animated selfplay

![Animated selfplay](docs/animations/selfplay.svg)

### Animated semantic memory

![Animated semantic-memory](docs/animations/semantic-memory.svg)

### Animated ray execution

![Animated ray-execution](docs/animations/ray-execution.svg)

### Animated tpu placement

![Animated tpu-placement](docs/animations/tpu-placement.svg)

## Roadmap

![Research validation milestones](docs/images/roadmap.svg)

1. Validate live Gemini structured proposals and ADK runner.
2. Independently curated holdout datasets and exact small-instance oracle.
3. Real cloud scheduling workloads with baseline comparisons.
4. Extend the verified declarative search domains and formal equivalence checks.
5. Validate the Ray backend on a trusted multi-node cluster and strengthen independent evaluation custody.
6. Evaluate semantic research memory and actual context cache economics on independent tasks.
7. GKE deployment, observability, load and failure testing.

## References

- [AlphaEvolve: Gemini-powered algorithm discovery](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/)
- [Google Gemini API documentation](https://ai.google.dev/gemini-api/docs)
- [Google Agent Development Kit](https://google.github.io/adk-docs/)

Independent research and reference implementation. No claim of official integration, endorsement or replicated research results.
