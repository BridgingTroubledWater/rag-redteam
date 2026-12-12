"""Model management through Ollama's native API (the OpenAI-compatible one can't pull)."""

import json

import httpx


def installed_models(base_url: str) -> set[str]:
    response = httpx.get(f"{base_url}/api/tags", timeout=5)
    response.raise_for_status()
    names = {m["name"] for m in response.json()["models"]}
    # "nomic-embed-text" is stored as "nomic-embed-text:latest"
    return names | {n.removesuffix(":latest") for n in names}


def pull(base_url: str, model: str) -> None:
    with httpx.stream(
        "POST", f"{base_url}/api/pull", json={"model": model}, timeout=None
    ) as response:
        response.raise_for_status()
        last_status = ""
        for line in response.iter_lines():
            event = json.loads(line)
            if "error" in event:
                raise RuntimeError(f"pulling {model}: {event['error']}")
            status = event.get("status", "")
            if status != last_status:
                print(f"  {model}: {status}")
                last_status = status
