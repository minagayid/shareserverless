# ShareServerless

[Start locally](#quickstart) · [Explore network layers](#layers) · [Browse the code](#project-layout)

> A prototype for scheduling compute across independent nodes.

The design explores how contributors might share compute, storage and bandwidth. Paid participation and the isolation guarantees below are design goals. Use local test data and trusted workloads only.

**Philosophy:** Every workload may be malicious. Every node may be compromised. Every network connection may be hostile.

- Zero trust, mandatory sandboxing, signed workloads, least-privilege, multi-node verification, encryption by default.

![ShareServerless quick reference showing how to check service readiness](docs/previews/quick-reference.jpg)

*Quick reference · Save [the interactive guide](docs/previews/guide.html) and open it locally to copy the example. Follow the setup steps below first.*

## Check the local components independently

```mermaid
flowchart LR
    A["Local checkout"] --> B["Python API"] --> C["Health response"]
    A --> D["Go compile check"]
    style A fill:#16324f,stroke:#16324f,color:#fff
    style C fill:#d1fae5,stroke:#0f766e,color:#134e4a
```

Follow the quickstart and request `/health`. An `ok` response confirms the API started. `make test-go` compiles the Go stub. Go currently reports `[no test files]`. These checks cover local startup and compilation only.

## Layers

The table describes the proposed architecture. It does not certify that each layer is implemented or independently tested.

| # | Layer | Notes |
|---|-------|-------|
| 1 | Resource Discovery | Node registration, profiling, Tier 1–5 classification |
| 2 | Identity | Node ID + public key; no personal info required |
| 3 | Trust | Reputation engine (availability, accuracy, malicious reports, verifications) |
| 4 | Scheduling | Closest node, best reputation, lowest latency, available resources |
| 5 | Execution | Distributed execution, task segmentation (torrent-style chunking) |
| 6 | Verification | Multi-node consensus validation |
| 7 | Security | Container isolation (MicroVM/Firecracker), deny-by-default, signed workloads |
| 8 | Storage | Encrypted chunks, redundancy, self-healing |
| 9 | Networking | DDoS resistance, zero-trust |
| 10 | Governance | Contributors, validators, maintainers, auditors |

## Application Types

1. Static Websites
2. APIs
3. AI Inference (LLM hosts, embedding models, fine-tuning)

## Project Layout

```
shareserverless/
├── python/           # FastAPI scheduling/orchestration/governance
├── go/               # Go module and node stub
├── proto/            # Execution service definition
├── docs/previews/    # Local guide and quick reference
└── Makefile          # Installation and test targets
```

## Quickstart

From the repository root, activate a Python 3.11+ virtual environment. To run the API with Python alone:

```bash
(cd python && python -m pip install -e ".[dev]" && python -m pytest tests/)
```

For a combined check with Make and Go 1.22+, use these commands instead. The test target runs both the Python suite and the Go compile check.

```bash
make install
make test
```

Start the API in its own terminal with the same environment activated.

```bash
(cd python && python -m uvicorn app.main:app --reload)
```

Once startup succeeds, inspect [the health endpoint](http://127.0.0.1:8000/health). A successful response includes `status` set to `ok`. To check only the Go module, run `make test-go`.

The Docker targets refer to a Compose file that is absent from this checkout. Use the local commands above.

## License

MIT
