"""Database engine and session handling."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# Options that Aiven puts in its copied URI but mysql-connector rejects
# ("Unsupported argument 'ssl-mode'"). SSL is still used: mysql-connector
# negotiates it by default when the server (Aiven) requires it.
_UNSUPPORTED = {"ssl-mode", "ssl_mode", "sslmode"}
_BOOLEAN_CONNECT_OPTIONS = {
    "allow_local_infile",
    "autocommit",
    "compress",
    "consume_results",
    "force_ipv6",
    "get_warnings",
    "pool_reset_session",
    "raise_on_warnings",
    "ssl_disabled",
    "ssl_verify_cert",
    "ssl_verify_identity",
    "use_pure",
    "use_unicode",
}


def _parse_bool(value: str, option: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes", "on"}:
        return True
    if normalized in {"false", "0", "no", "off"}:
        return False
    raise ValueError(f"Database option {option!r} must be a boolean.")


def _prepare_url(raw: str) -> tuple[URL, dict[str, bool]]:
    url = make_url(raw.strip().strip('"').strip("'"))
    query = {}
    connect_args = {}
    for key, value in url.query.items():
        option = key.lower()
        if option in _UNSUPPORTED:
            continue
        if option in _BOOLEAN_CONNECT_OPTIONS:
            if not isinstance(value, str):
                raise ValueError(f"Database option {key!r} must be specified once.")
            # mysql-connector's C extension validates these as real bools;
            # SQLAlchemy otherwise forwards URL query values as strings.
            connect_args[option] = _parse_bool(value, key)
        else:
            query[key] = value
    return url.set(query=query), connect_args


DATABASE_URL, url_connect_args = _prepare_url(settings.database_url)

connect_args = dict(url_connect_args)
if DATABASE_URL.drivername.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    # Keep committed ORM objects usable for response serialization without an
    # implicit SELECT (or an explicit refresh) after each write.
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for every ORM model."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
