from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from goarena.sgf import write_sgf
from goarena.web.server import create_app

pytestmark = pytest.mark.integration

BOTS = Path(__file__).parents[2] / "bots"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(bots=BOTS, runs=tmp_path))


def test_watch_streams_one_message_per_move_then_the_result(client, tmp_path):
    messages = []
    with client.websocket_connect("/ws/watch?black=random_bot&white=random_bot&size=5") as ws:
        while not messages or messages[-1]["type"] != "result":
            messages.append(ws.receive_json())
    start, *moves, result = messages
    assert start["type"] == "start"
    assert [m["type"] for m in moves] == ["move"] * result["moves"]
    assert (tmp_path / result["game"]).exists()
    assert client.get("/api/games").json() == [result["game"]]
    last = client.get(f"/api/games/{result['game']}").json()["frames"][-1]
    assert last["board"] == moves[-1]["frame"]["board"]


@pytest.mark.parametrize("name", ["nope", "../scripts/bench_random"])
def test_watch_only_loads_listed_bots(client, name):
    with client.websocket_connect(f"/ws/watch?black={name}&white=random_bot") as ws:
        assert ws.receive_json()["type"] == "error"


def test_replay_returns_the_engine_position(client):
    data = client.post("/api/replay", content=write_sgf([12, 6], size=5, black="a")).json()
    assert data["black"] == "a"
    assert data["frames"][-1]["board"][12] == "X"
    assert data["frames"][-1]["board"][6] == "O"


@pytest.mark.parametrize("text", ["not sgf", "(;SZ[5];B[aa];W[aa])"])
def test_replay_rejects_bad_sgf_with_a_message(client, text):
    response = client.post("/api/replay", content=text)
    assert response.status_code == 400
    assert response.json()["detail"]


def test_saved_games_cannot_escape_the_runs_folder(client, tmp_path):
    (tmp_path.parent / "outside.sgf").write_text(write_sgf([], size=5))
    assert client.get("/api/games/%2E%2E/outside.sgf").status_code == 404


def test_other_hosts_and_origins_are_refused(client):
    assert client.get("/api/bots", headers={"host": "evil.example"}).status_code == 400
    url = "/ws/watch?black=random_bot&white=random_bot"
    with pytest.raises(WebSocketDisconnect):
        client.websocket_connect(url, headers={"origin": "http://evil.example"}).__enter__()


def until(ws, kind):
    while (message := ws.receive_json())["type"] != kind:
        pass
    return message


def test_a_human_move_is_answered_and_an_illegal_one_refused(client):
    with client.websocket_connect("/ws/play?bot=random_bot&size=5") as ws:
        until(ws, "start")
        ws.send_json({"move": 12})
        assert until(ws, "move")["frame"]["board"][12] == "X"
        until(ws, "move")  # the bot replies
        ws.send_json({"move": 12})
        assert "occupied" in until(ws, "illegal")["message"]
        ws.send_json({"resign": True})
        result = until(ws, "result")
    assert (result["winner"], result["reason"]) == ("white", "resign")


def test_only_one_human_seat(client):
    url = "/ws/play?bot=random_bot&size=5"
    with client.websocket_connect(url) as first:
        until(first, "start")
        with client.websocket_connect(url) as second:
            assert "already being played" in second.receive_json()["message"]
    with client.websocket_connect(url) as again:
        assert again.receive_json()["type"] == "start"
