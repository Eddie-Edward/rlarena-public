"""Tests for the run management API."""

from __future__ import annotations

import uuid


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "rlarena-backend"


def test_create_run_enqueues_and_persists(client, enqueued):
    payload = {
        "name": "api-test-run",
        "seed": 7,
        "config": {"board_size": 10, "max_episodes": 50},
    }
    res = client.post("/api/runs", json=payload)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == "queued"
    run_id = body["id"]

    # The training job was enqueued exactly once with the new run id.
    assert len(enqueued) == 1
    assert str(enqueued[0]) == run_id

    # And the run is retrievable with its config echoed back.
    detail = client.get(f"/api/runs/{run_id}").json()
    assert detail["name"] == "api-test-run"
    assert detail["config"]["board_size"] == 10
    assert detail["best_replay"] is None


def test_algorithm_reflects_double_dqn_flag(client):
    # Default is vanilla DQN.
    default_id = client.post("/api/runs", json={"name": "vanilla"}).json()["id"]
    assert client.get(f"/api/runs/{default_id}").json()["algorithm"] == "dqn"

    # Opting into Double DQN is reflected in the run's algorithm.
    dd = client.post("/api/runs", json={"name": "double", "config": {"double_dqn": True}}).json()[
        "id"
    ]
    detail = client.get(f"/api/runs/{dd}").json()
    assert detail["algorithm"] == "double_dqn"
    assert detail["config"]["double_dqn"] is True


def test_list_runs_orders_newest_first(client):
    for name in ("first", "second", "third"):
        client.post("/api/runs", json={"name": name})
    runs = client.get("/api/runs").json()
    assert [r["name"] for r in runs] == ["third", "second", "first"]


def test_cancel_run_marks_cancelling(client):
    run_id = client.post("/api/runs", json={"name": "to-cancel"}).json()["id"]
    res = client.post(f"/api/runs/{run_id}/cancel")
    assert res.status_code == 200
    assert res.json()["status"] == "cancelling"


def test_get_unknown_run_returns_404(client):
    res = client.get(f"/api/runs/{uuid.uuid4()}")
    assert res.status_code == 404


def test_invalid_config_is_rejected(client):
    # Unknown config key.
    assert client.post("/api/runs", json={"name": "x", "config": {"bogus": 1}}).status_code == 422
    # Board size out of allowed range.
    assert (
        client.post("/api/runs", json={"name": "x", "config": {"board_size": 2}}).status_code == 422
    )
    # Missing required name.
    assert client.post("/api/runs", json={"config": {}}).status_code == 422


def test_replay_404_when_missing(client):
    run_id = client.post("/api/runs", json={"name": "no-replay"}).json()["id"]
    assert client.get(f"/api/runs/{run_id}/replay").status_code == 404
    assert client.get(f"/api/runs/{run_id}/metrics").json() == []
