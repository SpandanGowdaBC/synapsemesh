import asyncio
import unittest
from unittest.mock import MagicMock

from app.agents.mesh_coordinator import AgentMeshCoordinator


class TestFullSynapseMesh(unittest.TestCase):

    def setUp(self):
        self.graph_engine = MagicMock()
        self.graph_engine.index_agent_execution.return_value = {
            "relationships_created": 2,
            "status": "GRAPH_INDEXED",
        }
        self.coordinator = AgentMeshCoordinator(graph_engine=self.graph_engine)

    def test_pipeline_execution(self):
        res = asyncio.run(self.coordinator.execute_goal_pipeline("Audit system security logs"))

        self.assertEqual(res["execution_status"], "SUCCESS")
        self.assertEqual(res["total_steps"], 3)
        self.assertEqual(res["pipeline_results"][0]["agent"], "PIIAgent")
        self.assertEqual(self.graph_engine.index_agent_execution.call_count, 3)


if __name__ == "__main__":
    unittest.main()
