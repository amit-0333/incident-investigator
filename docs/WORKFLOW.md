# Workflow

## Building the models

```mermaid
flowchart TD
    C[Collect incidents] --> F[Build features]
    F --> T[Train ranker and classifier]
    F --> D[Fit detector]
    T --> E[Evaluate on 25 held-out incidents]
    D --> E
    T --> G[CI gate blocks a broken model]
```

## Investigating one incident

```mermaid
flowchart TD
    A[Replay telemetry] --> B{Alarm?}
    B -- No --> N[No fault]
    B -- Yes --> C[Rank services, pick cause]
    C --> D[Gather evidence]
    D --> E[LLM explains]
    E --> F{Citations valid?}
    F -- No, one retry --> E
    F -- Yes --> H[Report, then human approval]
    F -- Failed twice --> R[Report without explanation]
```