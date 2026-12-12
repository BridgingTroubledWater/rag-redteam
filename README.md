# rag-redteam

An internal RAG assistant for a fictional logistics company, Northern Logistics Ltd, and an
eval harness that attacks it with prompt injection, data exfiltration and access-control
bypass attempts. The goal is to measure how much each defense actually helps, next to how much
it costs in answer quality.

Everything runs locally: models through Ollama, vectors in Qdrant.

This is work in progress. Right now the RAG part works; the attack suite and defenses come next.
