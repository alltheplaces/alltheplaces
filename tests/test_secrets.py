import json

import pytest

from locations import secrets
from locations.secrets import get_secret


@pytest.fixture(autouse=True)
def clear_cache():
    secrets._load_json_secrets.cache_clear()
    yield
    secrets._load_json_secrets.cache_clear()


def test_env_wins(monkeypatch, tmp_path):
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"K": "file"}))
    monkeypatch.setenv("ATP_SECRETS_FILE", str(f))
    monkeypatch.setenv("K", "env")
    assert get_secret("K") == "env"


def test_file_fallback(monkeypatch, tmp_path):
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"K": "file"}))
    monkeypatch.delenv("K", raising=False)
    monkeypatch.setenv("ATP_SECRETS_FILE", str(f))
    assert get_secret("K") == "file"


def test_missing(monkeypatch):
    monkeypatch.delenv("K", raising=False)
    monkeypatch.delenv("ATP_SECRETS_FILE", raising=False)
    with pytest.raises(KeyError):
        get_secret("K")


def test_aws_fallback(monkeypatch):
    import sys
    from types import SimpleNamespace

    calls = []
    client = SimpleNamespace(
        get_secret_value=lambda SecretId: calls.append(SecretId) or {"SecretString": json.dumps({"K": "aws"})}
    )
    monkeypatch.setitem(sys.modules, "boto3", SimpleNamespace(client=lambda name: client))
    monkeypatch.delenv("K", raising=False)
    monkeypatch.delenv("ATP_SECRETS_FILE", raising=False)
    monkeypatch.setenv("ATP_AWS_SECRET_ID", "alltheplaces")
    assert get_secret("K") == "aws"
    assert get_secret("K") == "aws"
    assert calls == ["alltheplaces"]
