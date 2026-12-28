"""Local web board. Binds to 127.0.0.1 only; bot files are trusted code."""

import asyncio
import contextlib
import json
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from goarena.agents import BotLoadError, load_agent
from goarena.match import play_match, save_sgf
from goarena.sgf import SgfError, read_sgf
from goarena.tournament import SCHEMA_VERSION
from goarena.web.frames import frame, frames
from goarena.web.human import HumanAgent

STATIC = Path(__file__).parent / "static"
HOSTS = ["127.0.0.1", "localhost", "testserver"]
MAX_SGF_BYTES = 1_000_000
DEFAULT_PORT = 8000


class _Closed(Exception):
    """The browser went away, so stop the match."""


def _replay(text: str) -> dict:
    try:
        game = read_sgf(text)
        positions = frames(game.moves, game.size, game.komi)
    except (SgfError, ValueError) as error:
        raise HTTPException(400, str(error)) from error
    return {
        "size": game.size,
        "komi": game.komi,
        "black": game.black or "Black",
        "white": game.white or "White",
        "result": game.result,
        "frames": positions,
    }


def _same_origin(socket_: WebSocket) -> bool:
    """Stop other web pages from driving the local server."""
    origin = socket_.headers.get("origin")
    return origin is None or origin.split("//")[-1] == socket_.headers.get("host")


def create_app(bots: Path = Path("bots"), runs: Path = Path("runs")) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)
    seat = threading.Lock()

    def bot_path(name: str) -> Path:
        # Only files listed from the bots folder: loading a bot runs its code.
        path = bots / f"{name}.py"
        if name not in bot_names():
            raise BotLoadError(f"no bot called {name!r} in {bots}")
        return path

    def bot_names() -> list[str]:
        return sorted(path.stem for path in bots.glob("*.py") if not path.name.startswith("_"))

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/api/bots")
    def list_bots() -> list[str]:
        return bot_names()

    @app.get("/api/games")
    def list_games() -> list[str]:
        paths = sorted(runs.rglob("*.sgf"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [path.relative_to(runs).as_posix() for path in paths[:200]]

    @app.get("/api/games/{name:path}")
    def saved_game(name: str) -> dict:
        path = (runs / name).resolve()
        if not (path.is_relative_to(runs.resolve()) and path.suffix == ".sgf" and path.is_file()):
            raise HTTPException(404, "No such game")
        return _replay(path.read_text(encoding="utf-8", errors="replace"))

    @app.get("/api/tournaments")
    def list_tournaments() -> list[str]:
        paths = sorted(runs.glob("*/results.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [path.parent.name for path in paths]

    @app.get("/api/tournaments/{name}")
    def tournament(name: str) -> dict:
        if name not in list_tournaments():
            raise HTTPException(404, "No such tournament")
        report = json.loads((runs / name / "results.json").read_text(encoding="utf-8"))
        if report.get("schema_version") != SCHEMA_VERSION:
            raise HTTPException(400, "Results were written by a different goarena version")
        return report

    @app.post("/api/replay")
    async def replay(request: Request) -> dict:
        body = await request.body()
        if len(body) > MAX_SGF_BYTES:
            raise HTTPException(413, "SGF file is too large")
        return _replay(body.decode("utf-8", errors="replace"))

    async def open_socket(websocket: WebSocket) -> bool:
        if not _same_origin(websocket):
            await websocket.close(code=1008)
            return False
        await websocket.accept()
        return True

    async def fail(websocket: WebSocket, message: str) -> None:
        await websocket.send_json({"type": "error", "message": message})
        await websocket.close()

    def load_bot(name: str, size: int):
        if not 5 <= size <= 19:
            raise BotLoadError("board size must be between 5 and 19")
        return load_agent(bot_path(name))

    async def stream(
        websocket: WebSocket,
        agents: tuple,
        stem: str,
        size: int,
        komi: float,
        human: HumanAgent | None = None,
    ) -> None:
        """Run a match in a thread and send each position to the browser."""
        loop = asyncio.get_running_loop()
        messages: asyncio.Queue = asyncio.Queue()
        closed = threading.Event()

        def send(message: dict | None) -> None:
            loop.call_soon_threadsafe(messages.put_nowait, message)

        def run() -> None:
            positions = frames([], size, komi)

            def on_move(state) -> None:
                if closed.is_set():
                    raise _Closed
                positions.append(frame(state, positions[-1]))
                send({"type": "move", "frame": positions[-1]})

            send(
                {
                    "type": "start",
                    "size": size,
                    "komi": komi,
                    "black": agents[0].name,
                    "white": agents[1].name,
                    "frame": positions[0],
                }
            )
            try:
                result = play_match(*agents, size=size, komi=komi, time_limit=5, on_move=on_move)
                if not closed.is_set():
                    path = save_sgf(result, runs, stem)
                    send({"type": "result", "game": path.name} | result.as_dict())
            except _Closed:
                pass
            finally:
                send(None)

        async def receive() -> None:
            while True:
                text = await websocket.receive_text()
                if human is None:
                    continue
                try:
                    request = json.loads(text)
                    if request.get("resign"):
                        human.resign()
                    else:
                        human.submit(request["move"])
                except (ValueError, KeyError, AttributeError) as error:
                    send({"type": "illegal", "message": str(error)})

        threading.Thread(target=run, daemon=True).start()
        receiver = asyncio.create_task(receive())
        try:
            while True:
                next_message = asyncio.create_task(messages.get())
                await asyncio.wait({next_message, receiver}, return_when=asyncio.FIRST_COMPLETED)
                if receiver.done():
                    next_message.cancel()
                    break
                if (message := next_message.result()) is None:
                    await websocket.close()
                    break
                await websocket.send_json(message)
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            closed.set()
            receiver.cancel()
            with contextlib.suppress(asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
                await receiver
            if human:
                human.resign()  # wake the match thread so it can end

    @app.websocket("/ws/watch")
    async def watch(
        websocket: WebSocket, black: str, white: str, size: int = 9, komi: float = 7.5
    ) -> None:
        if not await open_socket(websocket):
            return
        try:
            # Loading runs the bot's code, which may be slow: keep it off the event loop.
            agents = (
                await asyncio.to_thread(load_bot, black, size),
                await asyncio.to_thread(load_bot, white, size),
            )
        except BotLoadError as error:
            await fail(websocket, str(error))
            return
        await stream(websocket, agents, f"{black}-vs-{white}", size, komi)

    @app.websocket("/ws/play")
    async def play(
        websocket: WebSocket, bot: str, color: str = "black", size: int = 9, komi: float = 7.5
    ) -> None:
        if not await open_socket(websocket):
            return
        # One human seat, so a second tab cannot take over a game in progress.
        if not seat.acquire(blocking=False):
            await fail(websocket, "A game is already being played in another tab")
            return
        try:
            try:
                opponent = await asyncio.to_thread(load_bot, bot, size)
            except BotLoadError as error:
                await fail(websocket, str(error))
                return
            human = HumanAgent()
            white = color == "white"
            agents = (opponent, human) if white else (human, opponent)
            stem = f"{bot}-vs-you" if white else f"you-vs-{bot}"
            await stream(websocket, agents, stem, size, komi, human)
        finally:
            seat.release()

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def _bind(port: int | None) -> socket.socket:
    """A localhost socket on port, or with no port named: 8000 if free, else any free one."""
    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind(("127.0.0.1", DEFAULT_PORT if port is None else port))
    except OSError:
        if port is not None:
            listener.close()
            raise
        listener.bind(("127.0.0.1", 0))
    return listener


def serve(bots: Path, runs: Path, port: int | None = None) -> None:
    listener = _bind(port)
    # Listen before printing the URL, so it is connectable as soon as a caller reads it.
    listener.listen()
    print(f"goarena: http://127.0.0.1:{listener.getsockname()[1]}", flush=True)
    config = uvicorn.Config(
        create_app(bots, runs), log_level="warning", timeout_graceful_shutdown=2
    )
    # uvicorn shuts down on Ctrl+C, then raises the signal again; that is a normal exit here.
    with contextlib.suppress(KeyboardInterrupt):
        uvicorn.Server(config).run(sockets=[listener])
