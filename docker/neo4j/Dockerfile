FROM neo4j:5-community
ENV NEO4J_AUTH=neo4j/taixing_secret
COPY neo4j/schemas/*.cypher /docker-entrypoint-initdb.d/
COPY neo4j/init/*.cypher /docker-entrypoint-initdb.d/
EXPOSE 7687 7474
