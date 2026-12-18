import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.agents.mesh_coordinator import AgentMeshCoordinator

app = FastAPI(title="SynapseMesh — Multi-Agent Knowledge Graph Service", version="1.1.0")
coordinator = AgentMeshCoordinator()

class GoalRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=1000)
    tenant_id: str = "default"

class CypherQueryRequest(BaseModel):
    cypher: str = Field(min_length=1, max_length=10000)

@app.get("/health")
def health_check():
    try:
        coordinator.graph_engine.verify_connectivity()
        return {"status": "HEALTHY", "service": "SynapseMesh", "neo4j": "CONNECTED"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {exc}") from exc

@app.post("/v1/mesh/plan")
def plan_goal(req: GoalRequest):
    subtasks = coordinator.planner.decompose_goal(req.goal.strip())
    return {"goal": req.goal.strip(), "decomposed_steps": subtasks}

@app.post("/v1/mesh/execute")
async def execute_goal(req: GoalRequest):
    try:
        return await coordinator.execute_goal_pipeline(req.goal.strip())
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Graph persistence failed: {exc}") from exc

@app.post("/v1/graph/cypher")
def run_cypher(req: CypherQueryRequest):
    try:
        return coordinator.graph_engine.run_read_query(req.cypher)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j query failed: {exc}") from exc

static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def read_root():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "SynapseMesh API is running"}
