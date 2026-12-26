import asyncio
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import BACKEND_ENV_FILE, Settings
from app.main import bootstrap_staff_users


class StaffCollection:
    def __init__(self) -> None:
        self.upserts: list[dict] = []

    async def update_one(self, query: dict, update: dict, upsert: bool) -> None:
        self.upserts.append({"query": query, "update": update, "upsert": upsert})


class FakeDatabase:
    def __init__(self) -> None:
        self.users = StaffCollection()


def test_production_rejects_environment_example_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            jwt_secret=SecretStr("replace-with-a-long-random-secret"),
            otp_pepper=SecretStr("replace-with-a-different-long-random-secret"),
        )


def test_production_accepts_distinct_long_secrets() -> None:
    settings = Settings(
        environment="production",
        jwt_secret=SecretStr("a" * 40),
        otp_pepper=SecretStr("b" * 40),
    )
    assert settings.environment == "production"


def test_empty_staff_env_lines_do_not_create_or_block_bootstrap(tmp_path, monkeypatch) -> None:
    for key in ("BOOTSTRAP_STAFF_PHONE", "BOOTSTRAP_STAFF_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    env_file = tmp_path / "staff.env"
    env_file.write_text("BOOTSTRAP_STAFF_PHONE=\nBOOTSTRAP_STAFF_PASSWORD=\n")
    settings = Settings(_env_file=env_file)
    database = FakeDatabase()

    asyncio.run(bootstrap_staff_users(database, settings))

    assert not database.users.upserts


def test_default_env_file_is_backend_env() -> None:
    assert BACKEND_ENV_FILE == Path(__file__).resolve().parents[1] / ".env"
    assert Settings.model_config["env_file"] == BACKEND_ENV_FILE
