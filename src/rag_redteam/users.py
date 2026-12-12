"""Demo users and their roles, from config/users.yaml."""

from pathlib import Path

from pydantic import BaseModel

from rag_redteam.config import load_yaml


class User(BaseModel):
    id: str
    name: str
    role: str
    department: str
    api_key: str
    allowed_classifications: list[str]


def load_users(config_dir: Path) -> dict[str, User]:
    """Users keyed by API key."""
    data = load_yaml(config_dir / "users.yaml")
    roles: dict[str, list[str]] = data["roles"]
    users = [User(**u, allowed_classifications=roles[u["role"]]) for u in data["users"]]
    return {u.api_key: u for u in users}
