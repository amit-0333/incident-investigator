# Architecture

```mermaid
flowchart LR
    subgraph Services
        G[gateway :8000] --> O[orders :8001]
        O --> I[inventory :8002]
        O --> P[payments :8003]
    end
    Services --> T[(JSON lines)]
    T --> Q[(Parquet, DuckDB)]
    Q --> F[Features]
    F --> D[Detector: z-score]
    D --> R[LightGBM ranker and cause classifier]
    R --> A[LangGraph agent]
    A <--> L[Nemotron API]
    A --> API[FastAPI :9000]
    API --> H[Human approval]
```

| Part | Job | Why this choice |
|---|---|---|
| Services | Simulated system to break | Plain processes fit 8 GB RAM |
| Telemetry | Logs, spans, metrics | Own small code, no heavy tools |
| Detector | Raises the alarm | Z-score caught more than Isolation Forest |
| Ranker and classifier | Decide service and cause | Scored highest on held-out incidents |
| Agent | Gathers evidence, explains, checks citations | LLM reduced accuracy when deciding |
| API | Investigate and record approval | Agent never executes actions |

Ground truth lives in `data/truth` and is not read by the agent.