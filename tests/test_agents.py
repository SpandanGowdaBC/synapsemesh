import asyncio
from unittest.mock import MagicMock

from app.agents.mesh_coordinator import AgentMeshCoordinator
from app.agents.planner import PlannerAgent
from app.graph.neo4j_engine import Neo4jKnowledgeGraphEngine

def test_planner_agent_decomposition():
    subtasks = PlannerAgent().decompose_goal("Audit system logs")
    assert len(subtasks) == 3
    assert subtasks[0]["assigned_agent"] == "PIIAgent"

def test_neo4j_graph_engine_executes_parameterized_cypher():
    record = {"memories_stored": 1}
    result = MagicMock()
    result.single.return_value = record
    session = MagicMock()
    session.run.return_value = result
    context = MagicMock()
    context.__enter__.return_value = session
    driver = MagicMock()
    driver.session.return_value = context

    engine = Neo4jKnowledgeGraphEngine(driver=driver)
    response = engine.index_agent_execution("TestAgent", "TestTask", ["mem_1"])

    assert response["status"] == "GRAPH_INDEXED"
    assert response["relationships_created"] == 2
    session.run.assert_called_once()
    assert session.run.call_args.kwargs["agent_name"] == "TestAgent"

def test_read_query_rejects_mutations():
    engine = Neo4jKnowledgeGraphEngine(driver=MagicMock())
    try:
        engine.run_read_query("MATCH (n) DELETE n")
        assert False, "mutation should be rejected"
    except ValueError as exc:
        assert "read-only" in str(exc)

def test_pipeline_execution_uses_graph_engine():
    graph = MagicMock()
    graph.index_agent_execution.return_value = {"relationships_created": 2, "status": "GRAPH_INDEXED"}
    coordinator = AgentMeshCoordinator(graph_engine=graph)

    response = asyncio.run(coordinator.execute_goal_pipeline("Audit system security logs"))

    assert response["execution_status"] == "SUCCESS"
    assert response["total_steps"] == 3
    assert graph.index_agent_execution.call_count == 3
