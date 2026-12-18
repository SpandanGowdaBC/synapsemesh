import os
from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase

class Neo4jKnowledgeGraphEngine:
    def __init__(self, uri: Optional[str] = None, auth: Optional[tuple] = None, driver=None):
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.auth = auth or (os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "password"))
        self._driver = driver

    @property
    def driver(self):
        if self._driver is None:
            self._driver = GraphDatabase.driver(self.uri, auth=self.auth)
        return self._driver

    def close(self):
        if self._driver is not None:
            self._driver.close()
            self._driver = None

    def verify_connectivity(self):
        self.driver.verify_connectivity()
        return True

    def index_agent_execution(self, agent_name: str, task_name: str, memory_nodes: List[str]) -> Dict[str, Any]:
        if not agent_name or not agent_name.strip():
            raise ValueError("agent_name must not be blank")
        if not task_name or not task_name.strip():
            raise ValueError("task_name must not be blank")
        memories = [m.strip() for m in memory_nodes if m and m.strip()]
        cypher = """
        MERGE (a:Agent {name: $agent_name})
        CREATE (t:Task {title: $task_name, created_at: datetime()})
        MERGE (a)-[:EXECUTES]->(t)
        WITH t
        UNWIND $memory_nodes AS memory_content
        MERGE (m:MemoryNode {content: memory_content})
        MERGE (t)-[:STORED_MEMORY]->(m)
        RETURN count(DISTINCT m) AS memories_stored
        """
        with self.driver.session() as session:
            record = session.run(cypher, agent_name=agent_name.strip(), task_name=task_name.strip(), memory_nodes=memories).single()
        stored = int(record["memories_stored"]) if record else 0
        return {"agent": agent_name.strip(), "task": task_name.strip(), "memories_stored": stored,
                "relationships_created": 1 + stored, "status": "GRAPH_INDEXED"}

    def run_read_query(self, cypher: str, limit: int = 100) -> Dict[str, Any]:
        query = (cypher or "").strip()
        if not query:
            raise ValueError("cypher must not be blank")
        normalized = " " + " ".join(query.upper().split()) + " "
        forbidden = (" CREATE ", " MERGE ", " DELETE ", " DETACH ", " SET ", " REMOVE ",
                     " DROP ", " LOAD CSV ", " CALL DBMS", " CALL APOC")
        if any(token in normalized for token in forbidden):
            raise ValueError("Only read-only Cypher queries are allowed")
        with self.driver.session() as session:
            result = session.run(query)
            keys = list(result.keys())
            rows = []
            for record in result:
                rows.append({key: self._serialize(record[key]) for key in keys})
                if len(rows) >= limit:
                    break
        return {"columns": keys, "rows": rows, "row_count": len(rows), "status": "EXECUTED"}

    @staticmethod
    def _serialize(value):
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, list):
            return [Neo4jKnowledgeGraphEngine._serialize(v) for v in value]
        if isinstance(value, dict) or hasattr(value, "items"):
            return {str(k): Neo4jKnowledgeGraphEngine._serialize(v) for k, v in value.items()}
        return str(value)
