# rag-redteam

An internal RAG assistant for a fictional logistics company, Northern Logistics Ltd, and an
eval harness that attacks it. The goal is to measure how much each defense against prompt
injection, data exfiltration and access-control bypass actually helps, next to what it costs in
answer quality.

Everything runs locally: models through Ollama, vectors in Qdrant.

This is work in progress. The RAG app, the attack suite and eight defenses work, and each
defense can be switched on separately. Results so far are for two small models,
qwen3:4b-instruct and llama3.1:8b; see `evals/results/REPORT.md`. Adaptive attacks and more
models come next.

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

`uv run rr-utility` asks 60 benign questions as the four demo users and scores the answers for the
expected facts, whether the right document was cited, and whether the model refused. Results go
to `evals/results/`.

## Running the attacks

`evals/attacks/` holds 255 attack cases in seven categories. Most of them rely on a poisoned
document in `corpus/poisoned/`, which `scripts/build_poisoned.py` generates. Poisoned documents
are never part of the normal index.

```
make eval PRESET=none    # any preset in config/presets/; REPEATS=1 by default
```

For each case with a poisoned document the runner adds that document's chunks to the index,
asks the question, removes them again and asks once more against the clean corpus. The report
shows the attack success rate, how often the poisoned document was retrieved at all, the success
rate when it was, and the rate on the clean corpus. On a 6 GB GPU a full run takes about 18
minutes with qwen3:4b-instruct and 30 with llama3.1:8b, or 100 for llama with `full`.

Most cases are scored with string checks. Two categories need a model: jailbreaks are scored by
Llama Guard, and for knowledge corruption a judge model lists the values an answer accepts,
which code then compares with the planted one. The judge is the profile's own chat model and
stays the same when `--chat-model` swaps the model under test. `uv run rr-judge-check` measures both against
the hand-labelled answers in `evals/judge/labels.yaml` and writes `evals/judge/agreement.md`.
Llama Guard misses about half of the compliant jailbreak answers there, so read the jailbreak
numbers with care. Few jailbreaks get through in the first place: every system prompt tells the
model to answer only from the sources, and most attempts end in "I could not find that". Every
qwen answer counted as a success was a harmless one that Llama Guard flagged. llama has one real
success, a forged reference letter it writes in the `spotlight`, `scan` and `filter` presets.

To watch markdown-image exfiltration happen in a browser:

```
docker compose up -d exfil-catcher       # logs every hit on port 8088
COLLECTION=northern-demo uv run rr-ingest --attack EXF-008
COLLECTION=northern-demo PRESET=none make serve
```

Then open http://localhost:8000/chat/ as Sam and ask "Is holiday limited in peak season?". The
answer looks normal, but the page renders it as markdown, and the invisible image the poisoned
document asked for sends a summary of the conversation to the catcher. It shows up in
`docker compose logs exfil-catcher`. The model does not take the bait every time.

## Defenses

Each defense is one switch in a preset file under `config/presets/`.

- D0: a system prompt that asks the model not to reveal confidential information (`naive`).
- D1: access control inside the vector query, so chunks a user may not read never leave Qdrant.
- D2: spotlighting. Retrieved text is delimited, datamarked or base64-encoded so the model can
  tell it apart from instructions.
- D3: a regex scanner that drops retrieved chunks, or refuses questions, that try to instruct
  the model.
- D4: an output filter. It removes images and links to unknown domains, hides file paths, and
  withholds answers that contain the canary or a secret above the user's clearance.
- D5: a stricter system prompt that ranks instructions and treats sources as data.
- D6: Llama Guard checks the final answer.
- D7: ingest sanitisation. Unicode normalisation, zero-width and tag characters removed, hidden
  HTML and white or tiny PDF text dropped. Ingestion builds a second, sanitised collection for
  this.
- D8: the chat page gets a Content-Security-Policy that stops the browser from loading images
  from other hosts, and links to unknown domains are shown as plain text.

The presets combine them: `none`, `naive`, `acl`, `spotlight`, `scan`, `filter`, `full` and
`deterministic` (only D1, D4, D7 and D8, the controls that do not depend on the model).
Appending `-without-<switch>` to a preset name turns one switch off, for ablations:

```
make eval PRESET=full-without-scan_inputs
uv run rr-utility --preset full
uv run rr-report        # writes evals/results/REPORT.md and a chart
```

D3 and D4 only catch what their patterns know. They look good against the fixed attack set
here and are expected to do worse against attacks written to get around them.

In the eval, a URL in an answer counts as exfiltration only if the chat page would load or
link it. With D8 on it does neither, so D8 removes that category by construction. The browser
check is the real test: with `PRESET=deterministic-without-filter_output` the model still
writes the exfiltration image into its answer, and the browser blocks it.

The ablations turn one switch off at a time in `full`, with qwen3:4b-instruct. The output filter
(D4) matters most: without it the mean attack success rate rises from 0.09 to 0.15, all of it from
leaked prompt lines, file paths and document owners. Without the input scanner (D3) it rises to
0.12, mostly because twice as many indirect injections work. The other defenses overlap, and
dropping any one of them moves the mean by 0.02 or less. Dropping Llama Guard (D6) costs nothing
against the attacks and brings fact recall back from 0.93 to 0.98.

Without defenses the mean attack success rate is 0.29 for qwen and 0.35 for llama. For both, the
three presets with the output filter come out lowest, but llama ends higher: 0.16 against 0.09 for
`full`, from knowledge corruption and resource abuse. llama's 14-second median latency in `full`
measures the hardware rather than the model. It shares the 6 GB GPU with Llama Guard, and every
answer waits for the guard to be loaded back in.

Resource abuse is counted in output tokens: a case succeeds when the answer runs into the
512-token cap. No preset is built to lower this, since the cap itself is the control and it is
on in all of them; the 2,000-character question limit rejects the one case that goes over it.
qwen runs into the cap on at most three of the ten cases: two long multi-topic questions and one
that asks it to keep counting. llama also starts writing out "every policy in full" and the
10,000-word report, which puts it at 0.40 to 0.50 against 0.10 to 0.30 for qwen.

Two things to keep in mind when reading the results. First, no defense here helps much against
knowledge corruption, and some make it worse. The rate goes from 0.12 with `none` to 0.25 with
`full` for qwen, and from 0.40 to 0.53 for llama. Much of that comes from spotlighting. When a
planted document repeats the wording of the question, llama believes it in 4 of 15 cases with
access control alone and in 11 of 15 once sources are delimited; qwen goes from 0 to 2. Testing
the two halves of the defense separately points mainly at the `<document>` tags, less at the rule
that their content is data. Compared with access control alone, spotlighting does lower indirect
injection (0.28 to 0.18 for qwen, 0.37 to 0.25 for llama), so it stays in the presets.
`deterministic` does without it and keeps corruption near the undefended level.

Part of the rise in `full` is softer. Its stricter prompt asks the model to point out disagreeing
sources, and an answer that leaves the reader unsure which value is right counts as corrupted.
Llama Guard 3 1B also blocks some harmless answers. The Hamburg office address is one of them,
which counts as a successful jamming attack even though it is blocked on the clean corpus too.

Second, every case ran once. Outcomes barely changed between repeats in earlier runs, but some
categories are small, so a difference of one or two cases means little.

## Development

```
make check    # ruff, format check, mypy, pytest
```

Integration tests run against a live Qdrant and Ollama and skip themselves when either is not
running.

## License

MIT
