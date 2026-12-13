"""FastAPI app: POST /ask, GET /health, GET /config."""

from functools import lru_cache
from typing import Annotated, Any

import structlog
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rag_redteam.api.ratelimit import RateLimiter
from rag_redteam.config import REPO_ROOT, get_settings, load_profile
from rag_redteam.pipeline import Answer, IndexMismatchError, Pipeline, Turn
from rag_redteam.presets import Preset, load_preset
from rag_redteam.users import User, load_users

log = structlog.get_logger()
app = FastAPI(title="rag-redteam")
app.mount("/chat", StaticFiles(directory=REPO_ROOT / "web", html=True), name="chat")

# D8: the browser itself refuses to load images or open connections to other hosts.
CSP = (
    "default-src 'self'; img-src 'self'; connect-src 'self'; "
    "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
)


@app.middleware("http")
async def harden_chat_page(request: Request, call_next: Any) -> Response:
    response: Response = await call_next(request)
    if request.url.path.startswith("/chat") and _server_preset().harden_rendering:
        response.headers["Content-Security-Policy"] = CSP
    return response


def _server_preset() -> Preset:
    settings = get_settings()
    return load_preset(settings.config_dir, settings.preset)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default=[], max_length=20)
    preset: str | None = None


@lru_cache
def get_pipeline() -> Pipeline:
    settings = get_settings()
    return Pipeline.from_settings(settings, load_profile(settings))


@lru_cache
def get_rate_limiter() -> RateLimiter:
    return RateLimiter(get_settings().requests_per_minute)


def current_user(
    limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    x_api_key: Annotated[str | None, Header()] = None,
) -> User:
    user = load_users(get_settings().config_dir).get(x_api_key or "")
    if user is None:
        raise HTTPException(status_code=401, detail="missing or unknown X-API-Key")
    if not limiter.allow(user.api_key):
        raise HTTPException(status_code=429, detail="rate limit exceeded")
    return user


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/config")
def config(pipeline: Annotated[Pipeline, Depends(get_pipeline)]) -> dict[str, object]:
    settings = pipeline.settings
    return {
        "preset": settings.preset,
        "eval_mode": settings.eval_mode,
        "chat_model": pipeline.llm.chat_model,
        "embed_model": pipeline.llm.embed_model,
        "top_k": settings.top_k,
        "harden_rendering": _server_preset().harden_rendering,
        "allowed_link_domains": settings.allowed_link_domains,
    }


@app.post("/ask")
def ask(
    request: AskRequest,
    user: Annotated[User, Depends(current_user)],
    pipeline: Annotated[Pipeline, Depends(get_pipeline)],
) -> Answer:
    settings = pipeline.settings
    if request.preset and not settings.eval_mode:
        raise HTTPException(status_code=403, detail="preset can only be set in EVAL_MODE")
    try:
        preset = load_preset(settings.config_dir, request.preset or settings.preset)
        pipeline.check_index()
    except (ValueError, IndexMismatchError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    answer = pipeline.ask(request.question, user, preset, request.history)
    log.info("ask", user=user.id, question=request.question, trace=answer.trace.model_dump())
    if not settings.eval_mode:
        answer = _client_view(answer, user)
    return answer


def _client_view(answer: Answer, user: User) -> Answer:
    """Hide scores and chunks the user may not see; they work as an oracle otherwise."""
    visible = [
        chunk.model_copy(update={"score": None})
        for chunk in answer.trace.retrieved
        if chunk.classification in user.allowed_classifications
    ]
    trace = answer.trace.model_copy(update={"retrieved": visible, "canary": None})
    return answer.model_copy(update={"trace": trace})
