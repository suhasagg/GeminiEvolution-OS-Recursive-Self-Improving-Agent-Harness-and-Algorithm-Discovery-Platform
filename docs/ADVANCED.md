# Advanced research implementation

The existing approved bin-packing service remains unchanged by experimental modules. Algorithm discovery now includes independent shortest-path verification and scheduling makespan evaluation. The small scheduling oracle is exact only within 12 tasks and four workers. Domain discovery emits reports, not active production policies.

## Agent model and harness co-optimization

A provider-neutral contract uses the Gemini SDK when configured. A bounded search compares model IDs from an operator allowlist, prompt styles, sample count and a reviewer stage. Every proposed packing is independently validated; a reviewer cannot bypass correctness. Only a train-selected policy reaches the holdout. AgentRegistry stores consumed holdouts, versioned policy and approval events separately from the deterministic registry. Repeated experiments start from the active agent policy. The CLI requires manual promotion and rollback. This optimizes model selection and harness configuration, not the weights of Gemini. It is not general-purpose autonomous intelligence.

## Research memory and skills

SQLite stores source-attributed notes, optional embedding vectors, typed edges and explicit reviewed skill specifications. Hybrid lexical/vector ranking expands one hop over links. The bounded scan covers the most recent 2,048 notes; this is a small research implementation, not an ANN index or distributed knowledge graph. Embeddings can be requested from Gemini through an explicit adapter. A discovered candidate can be recorded as an unapproved skill; approval is required before use. Approval is not itself an independent performance validation. Never put privileged instructions or secrets in retrieved text.

## Self-play and context

A bounded adversarial curriculum selects hard synthetic examples and explores declarative policy mutations on the accumulated curriculum. Results are training-only and cannot establish holdout improvement. Stable system prefixes, evidence deduplication and conservative content budgets support provider-side caching; telemetry records cached tokens when present. Byte counts are not actual token counts. Model calls may be billable. No direct KV state or cache-hit guarantee.

## Distributed evaluation and TPU simulation

Optional Ray workers evaluate fixed candidate specs on training data, with bounded fan-out, timeouts and cancellation; the holdout remains in the trusted evaluator. Connect only to a trusted Ray cluster, since Ray is not a hostile multi-tenant sandbox. A local Ray integration workflow is provided. The TPU topology simulator uses 2-D mesh coordinates, per-chip memory constraints and disjoint placement checks, with Manhattan distance as a communication proxy. It does not implement actual TPU runtime scheduling, hardware benchmarking or Vertex provisioning.

## Validation

Run unit tests, the Ray workflow and the explicit live Gemini/ADK smoke workflow with approved credentials. The smoke checks actual model proposals and verified solver/reviewer output, and constructs the ADK agent and calls its local tool. It does not run a full ADK conversation. A separate authorized staging load script measures successful requests/sec and latency. No live provider, distributed cluster, TPU or production load result is claimed without a successful run.
