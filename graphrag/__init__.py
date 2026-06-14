"""Taixing GraphRAG — hybrid retrieval system.

Layers:
  1. Structured: Neo4j + WorldState query
  2. Vector: embedding similarity search
  3. Memory: character memory retrieval
  4. LLM: context-aware response generation

Usage:
    from graphrag import hybrid_retrieve
    result = hybrid_retrieve("Who is Lu Yin?")
"""
