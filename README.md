# SynapseMesh

Multi-agent workflow orchestration with Neo4j-backed execution memory, built with Python and FastAPI.

![SynapseMesh Dashboard](docs/dashboard.png)

## What is real in this project

SynapseMesh decomposes a high-level goal into agent tasks, coordinates those tasks, and persists each execution path into Neo4j. The graph layer uses the official Neo4j Python driver and parameterized Cypher queries.

The dashboard calls the same backend APIs. It does **not** fabricate successful executions when the API or Neo4j is unavailable.

## Architecture

```text
Goal
  |
  v
PlannerAgent
  |
  v
AgentMeshCoordinator
  |
  +--> PIIAgent task
  +--> RAGAgent task
  +--> GraphAgent task
  |
  v
Neo4jKnowledgeGraphEngine
  |
  v
(:Agent)-[:EXECUTES]->(:Task)-[:STORED_MEMORY]->(:MemoryNode)
```

The current agent implementations are deterministic orchestration components; they are not autonomous LLM workers. The `openai`, Redis and HTTP client dependencies remain available for future extensions but are not required by the current execution path.

## API

- `GET /health` — verifies actual Neo4j connectivity and returns 503 when unavailable.
- `POST /v1/mesh/plan` — decomposes a goal into the configured task plan.
- `POST /v1/mesh/execute` — executes the task pipeline and persists graph relationships.
- `POST /v1/graph/cypher` — executes read-only Cypher inspection queries. Mutating queries are rejected.

## Run locally

Requirements: Docker and Python 3.11+.

Start Neo4j:

```bash
docker compose up -d
```

Install dependencies and start the FastAPI dashboard/API:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.api.server:app --reload --port 8001
```

Open the application on port `8001`. Neo4j Browser is exposed on port `7474`.

Default local Neo4j credentials used by Docker Compose are `neo4j/password`. Override runtime configuration with:

- `NEO4J_URI` (default `bolt://localhost:7687`)
- `NEO4J_USER` (default `neo4j`)
- `NEO4J_PASSWORD` (default `password`)

Do not use the default password outside local development.

## Tests

```bash
pytest -q
```

Tests mock the Neo4j driver where appropriate, so CI does not need a live database. The suite verifies planning, graph persistence calls, read-only Cypher enforcement and coordinator behavior.

## Reliability and scope

Neo4j errors are propagated to the API instead of being converted into fake success responses. The dashboard likewise displays backend failures honestly.

This is a portfolio-grade orchestration and graph-memory service. The current planner uses deterministic task decomposition; it should not be described as a fully autonomous production multi-agent AI platform.

## Author

Spandan Gowda B C
