# Data boundary

```mermaid
flowchart TD
  A[UCI ZIP] --> B[Read named CSV within size limit]
  B --> C{Digest and structure valid?}
  C -->|No| D[Reject and preserve previous file]
  C -->|Yes| E[Count repeated records]
  E --> F[Atomic replacement]
  F --> G[JSON summary]
```

The CLI owns network access. The ingestion function takes archive bytes and an output path so tests can exercise failure modes offline. A single local file fits the CPU budget. Introduce database storage only when persistent multi-request state is needed.

![Training, serving and review](ChurnOps.svg)

[Editable Graphviz source](ChurnOps.dot). The dashed arrows describe the closed historical comparison. A separate JSON linear scorer runs in each application. No registry alias controls a running worker. Monitoring cannot authorize a promotion.
