# Taixing AI Platform — Architecture

## Directory Structure

```
taixing-ai-platform/
  backend/         FastAPI server (thin orchestration layer)
  frontend/        Next.js dashboard
  postgres/        PostgreSQL schema + init scripts
  neo4j/           Neo4j constraints + seed data
  ingestion/       Ingestion pipeline (parse → normalize → load)
  graphrag/        GraphRAG retrieval system
  character_ai/    CharacterBrain + memory + chat
  tests/           Test suite
  docs/            Documentation
  docker/          Per-service Dockerfiles
  deploy/          Docker Compose + env templates
```

## System Architecture

```
┌─────────────┐     ┌──────────────┐
│  Frontend   │────▶│   Backend    │
│  (Next.js)  │     │  (FastAPI)   │
└─────────────┘     └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌──────────┐     ┌──────────┐     ┌──────────────┐
   │PostgreSQL│     │  Neo4j   │     │  LLM API     │
   │(relational)    │(graph)   │     │(OpenAI-compat)│
   └──────────┘     └──────────┘     └──────────────┘
'''

## Core Modules

### character_ai/
CharacterBrain 6-layer architecture:
- Profile, Personality, Memories, Goals, Relationships, CurrentState

### graphrag/
Hybrid retrieval: structured (Neo4j) + vector (embeddings) + LLM

### ingestion/
Pipeline: parse → normalize → deduplicate → resolve → load (PG + Neo4j)
