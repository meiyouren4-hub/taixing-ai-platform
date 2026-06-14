# Taixing AI Platform

A full-stack AI novel knowledge graph platform with character AI, world simulation, and GraphRAG retrieval.

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (optional, for PostgreSQL + Neo4j)

### Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
cp .env.template .env  # fill in secrets
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

### Docker Deployment

```bash
cp deploy/.env.template .env  # fill in secrets
bash deploy/deploy.sh
```

## Services

| Service    | URL                    |
|-----------|------------------------|
| Frontend  | http://localhost:3000  |
| Backend   | http://localhost:8000  |
| API Docs  | http://localhost:8000/docs |
| Neo4j     | http://localhost:7474  |

## API Endpoints

### Characters
- `GET /characters/` — list all
- `POST /characters/` — create
- `GET /characters/search/{q}` — search

### Graph
- `GET /graph/characters` — list graph nodes
- `GET /graph/relations?entity=X` — get relationships
- `GET /graph/explorer/network` — full network for explorer
- `GET /graph/explorer/expand/{entity}` — expand node

### Chat
- `POST /chat/character` — chat with character
- `GET /chat/brain/{name}` — character brain visualization

### World
- `GET /world/state` — current world state
- `POST /world/tick` — advance simulation
- `POST /world/reset` — reset world

### GraphRAG
- `POST /graph/query` — hybrid retrieval
- `POST /graph/query/v2` — multi-layer retrieval
