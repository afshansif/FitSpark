# Architecture

```mermaid
flowchart LR
  HF[Hugging Face CSV] --> E[enrich.py<br/>adds simulated columns]
  E --> H[(HDFS raw)]
  H --> C[cleaning.py on Spark] --> P[(HDFS clean, Parquet)]
  P --> N[Notebooks: SQL, text, quality]
  P --> M[Spark ML pipelines] --> S[(HDFS models)]
  E --> F[CSV files in date order] --> T[(HDFS stream)] --> W[Structured Streaming]
  S --> W
  S --> G[Gradio apps]
  S --> A[FastAPI]
  P --> A --> U[Flutter web app]
  E --> B[BigQuery load]
  E --> X[Power BI files]
```

The brief asks for this drawing by hand (step 8.2). This diagram documents the code and does not replace that drawing.
