// Run these in Neo4j Browser: http://localhost:7474
// Connect with neo4j / (your NEO4J_PASSWORD)

// 1) Overview counts
MATCH (n) RETURN labels(n) AS labels, count(*) AS count ORDER BY count DESC;

// 2) Sample entities
MATCH (n:Entity)
RETURN n.name AS name, n.summary AS summary
LIMIT 25;

// 3) Entity relationship graph (good for visualization — click "Graph" view)
MATCH (a:Entity)-[r]->(b:Entity)
RETURN a, r, b
LIMIT 100;

// 4) Episodes (raw provenance from tasks.db turns)
MATCH (e:Episodic)
RETURN e.name AS name, e.content AS content, e.created_at AS created_at
ORDER BY e.created_at DESC
LIMIT 20;

// 5) Facts / edges with temporal fields
MATCH ()-[r:RELATES_TO]->()
RETURN r.fact AS fact, r.valid_at AS valid_at, r.invalid_at AS invalid_at
LIMIT 50;

// 6) Filter by group_id (= user_id from tasks.db)
MATCH (n)
WHERE n.group_id = 'ksdyb'
RETURN labels(n) AS labels, n.name AS name, n.summary AS summary
LIMIT 50;

// 7) Ego neighborhood around a named entity (edit the name)
MATCH (center:Entity {name: 'AgentCore'})-[r]-(neighbor)
RETURN center, r, neighbor
LIMIT 50;
