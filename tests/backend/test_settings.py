"""Tests for the /settings endpoints: defaults on first use, partial updates and validation."""

import pytest


def test_get_settings_creates_defaults(client):
    response = client.get("/settings")

    assert response.status_code == 200
    settings = response.json()
    assert settings["id"] == 1
    assert settings["language"] == "es"
    assert settings["voice_enabled"] is False
    assert settings["model"] is None
    assert settings["persona"] is None


def test_patch_changes_only_sent_fields(client):
    response = client.patch("/settings", json={"language": "en"})

    assert response.status_code == 200
    assert response.json()["language"] == "en"
    assert response.json()["voice_enabled"] is False  # Not sent, so unchanged


def test_patch_is_saved(client):
    client.patch("/settings", json={"voice_enabled": True, "persona": "You are Nova."})

    response = client.get("/settings")

    assert response.json()["voice_enabled"] is True
    assert response.json()["persona"] == "You are Nova."


@pytest.mark.parametrize("language", ["fr", "ES", ""])
def test_patch_invalid_language_returns_422(client, language):
    response = client.patch("/settings", json={"language": language})

    assert response.status_code == 422
    assert client.get("/settings").json()["language"] == "es"  # Nothing was saved


def test_patch_null_is_ignored(client):
    response = client.patch("/settings", json={"language": None})

    assert response.status_code == 200
    assert response.json()["language"] == "es"


def test_patch_empty_string_clears_persona(client):
    client.patch("/settings", json={"persona": "You are Nova."})

    response = client.patch("/settings", json={"persona": ""})

    assert response.status_code == 200
    assert response.json()["persona"] == ""
