from dataclasses import dataclass, field


@dataclass(frozen=True)
class User:
    id: int
    login: str
    name: str
    password_hash: str | None = field(default=None, repr=False)
