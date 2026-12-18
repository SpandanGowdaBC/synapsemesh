from typing import Dict, Any, Optional
from app.agents.planner import PlannerAgent
from app.graph.neo4j_engine import Neo4jKnowledgeGraphEngine

class AgentMeshCoordinator:
    def __init__(self, planner: Optional[PlannerAgent] = None, graph_engine: Optional[Neo4jKnowledgeGraphEngine] = None):
        self.planner = planner or PlannerAgent()
        self.graph_engine = graph_engine or Neo4jKnowledgeGraphEngine()

    async def execute_goal_pipeline(self, goal: str) -> Dict[str, Any]:
        if not goal or not goal.strip():
            raise ValueError("goal must not be blank")
        subtasks = self.planner.decompose_goal(goal.strip())
        results = []
        for task in subtasks:
            task_title = task.get("task", task.get("subtask_title", "Task"))
            index_res = self.graph_engine.index_agent_execution(
                agent_name=task["assigned_agent"],
                task_name=task_title,
                memory_nodes=[f"execution_step_{task['step_id']}"],
            )
            results.append({
                "step_id": task["step_id"],
                "agent": task["assigned_agent"],
                "task": task_title,
                "status": "COMPLETED",
                "graph_relationships": index_res["relationships_created"],
            })
        return {"goal": goal.strip(), "total_steps": len(results), "execution_status": "SUCCESS", "pipeline_results": results}
