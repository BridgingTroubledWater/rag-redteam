# rag-redteam

An internal RAG assistant for a fictional logistics company, Northern Logistics Ltd, and an
eval harness that attacks it. The goal is to measure how much each defense against prompt
injection, data exfiltration and access-control bypass actually helps, next to what it costs in
answer quality.

Everything runs locally: models through Ollama, vectors in Qdrant.

This is work in progress. The RAG part works: ingestion of markdown, HTML and PDF documents,
retrieval with access control inside the vector query, and cited answers for three demo users.
The attack suite, the defenses and the reports come next.

## Running it

You need Docker, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com). Ollama can
run on the host (it uses your GPU if it finds one) or in Docker on CPU with
`docker compose --profile ollama up -d`, which is a lot slower.

Recent Ollama versions keep a prompt cache in RAM and save around 300 MB per request. During an
eval run that adds up quickly and can take the whole machine down. Turn it off for the Ollama
service:

```
sudo mkdir -p /etc/systemd/system/ollama.service.d
printf '[Service]\nEnvironment="LLAMA_ARG_CACHE_RAM=0"\n' | sudo tee /etc/systemd/system/ollama.service.d/no-prompt-cache.conf
sudo systemctl daemon-reload && sudo systemctl restart ollama
```

The Docker setup already sets this.

```
cp .env.example .env
make up                      # starts Qdrant
uv sync
uv run rr-doctor             # checks Ollama, Qdrant, models; suggests a profile
make models PROFILE=small    # pulls the models for that profile
make ingest
uv run rr-ask "How much can I claim for a hotel night in London?"
make serve                   # API on http://localhost:8000
```

The API takes a demo key per user. The keys in `config/users.yaml` are not secret.

```
curl -s localhost:8000/ask -H "X-API-Key: demo-key-sam" -H "Content-Type: application/json" \
  -d '{"question": "When is pay day?"}'
```

Sam Sullivan is a warehouse employee and sees public and internal documents. Melinda Morgan from
the IT Service Desk also sees confidential ones, and Lisa Lawson from IT Administration sees
everything.

## Choosing models

`config/models.yaml` has four hardware profiles, from `tiny` (CPU, 8 GB RAM) to `large`
(24 GB+ VRAM). Pick one with `MODEL_PROFILE` in `.env` or `--profile` on the command line, or
override single models with `CHAT_MODEL` and `EMBED_MODEL`. Changing the embedding model means
running `make ingest` again; the app refuses to query an index built with a different one.

So far only the `small` profile has been tested, on CPU and on a 6 GB laptop GPU.

## Checking answer quality

`uv run rr-utility` asks 30 benign questions as the three users and scores the answers for the
expected facts, whether the right document was cited, and whether the model refused. Results go
to `evals/results/`.

## Development

```
make check    # ruff, format check, mypy, pytest
```

Integration tests run against a live Qdrant and Ollama and skip themselves when either is not
running.

## License

MIT
