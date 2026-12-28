import { drawBoard, drawTape, pointName } from "./board.js";

const $ = (selector) => document.querySelector(selector);
const scrub = $("#scrub");

// The game on screen. `following` means: advance to new positions as they are available.
let game = emptyGame(9);
let socket = null;
let timer = null;
// Human play: the colour being played, whether a move is in flight, and the keyboard point.
let human = null;

function emptyGame(size) {
  return { size, frames: [], index: 0, black: "Black", white: "White", following: false, outcome: "" };
}

function status(text, error = false) {
  $("#status").textContent = text;
  $("#status").classList.toggle("error", error);
}

function render() {
  const frame = game.frames[game.index];
  const atEnd = game.index >= game.frames.length - 1;
  const myTurn = human && !game.outcome && atEnd && !human.sent && frame?.to_move === human.color;
  const focused = $("#board").contains(document.activeElement);
  drawBoard($("#board"), game.size, frame, myTurn && {
    color: human.color,
    cursor: human.cursor,
    play: (point) => send({ move: point }),
    moveCursor: (point) => (human.cursor = point),
  });
  if (focused) $(`#board [data-point="${human?.cursor}"]`)?.focus();
  $("#turn-actions").hidden = !human || !!game.outcome;
  // Playback pacing has no meaning in a live game of your own.
  $("#play").hidden = $(".speed").hidden = !!human && !game.outcome;
  $("#pass").disabled = $("#resign").disabled = !myTurn;
  drawTape($("#chart"), game.frames, game.index);
  scrub.max = Math.max(game.frames.length - 1, 0);
  scrub.value = game.index;
  const move = frame?.move;
  $("#counter").textContent =
    move == null ? `Move ${game.index}` : `Move ${game.index} · ${pointName(move, game.size)}`;
  for (const color of ["black", "white"]) {
    const card = $(`#player-${color}`);
    card.querySelector(".name").textContent = game[color];
    card.querySelector(".captures").textContent = frame?.captures[color] ?? 0;
    // Area only means something once the game is over.
    card.querySelector(".area").textContent = atEnd && game.outcome ? frame.area[color] : "–";
    card.classList.toggle("turn", !!frame && !(atEnd && game.outcome) && frame.to_move === color);
  }
  $("#play").textContent = game.following ? "Pause" : "Play";
  for (const id of ["first", "back"]) $(`#${id}`).disabled = game.index === 0;
  for (const id of ["forward", "last"]) $(`#${id}`).disabled = atEnd;
  $("#play").disabled = game.frames.length < 2;
  if (atEnd && game.outcome) status(game.outcome);
  else if (!$("#status").classList.contains("error")) status("");
}

function go(index) {
  game.index = Math.max(0, Math.min(index, game.frames.length - 1));
  render();
}

function step() {
  if (game.following && game.index < game.frames.length - 1) go(game.index + 1);
  else if (game.following && !socket) {
    game.following = false;
    render();
  }
}

function setSpeed() {
  clearInterval(timer);
  timer = setInterval(step, Number($("#speed").value));
}

function outcome(winner, reason, size) {
  const name = winner === "black" ? size.black : size.white;
  const why = {
    score: "on area",
    move_limit: "on area at the move limit",
    resign: "by resignation",
    illegal_move: "after an illegal move",
    timeout: "on time",
    crash: "after a crash",
    bad_output: "after bad output",
  }[reason];
  const color = winner === "black" ? "Black" : "White";
  return `${color} (${name}) wins ${why}`;
}

function send(request) {
  if (request.move !== undefined) status("");
  human.sent = true;
  socket.send(JSON.stringify(request));
  render();
}

function stop() {
  socket?.close();
  socket = null;
  human = null;
}

function start(event, path) {
  event.preventDefault();
  stop();
  status("");
  const form = new FormData(event.target);
  const size = Number(form.get("size"));
  const player =
    path === "play" ? { color: form.get("color"), sent: false, cursor: Math.floor((size * size) / 2) } : null;
  human = player;
  const ws = new WebSocket(`ws://${location.host}/ws/${path}?${new URLSearchParams(form)}`);
  socket = ws;
  ws.onmessage = ({ data }) => {
    if (ws !== socket) return;
    const message = JSON.parse(data);
    if (message.type === "start") {
      game = emptyGame(message.size);
      Object.assign(game, { black: message.black, white: message.white, following: true });
      game.frames = [message.frame];
    } else if (message.type === "move") {
      game.frames.push(message.frame);
      if (human) {
        human.sent = false;
        // Your move and the reply show at once; there is nothing to pace.
        game.index = game.frames.length - 1;
      }
    } else if (message.type === "result") {
      game.outcome = outcome(message.winner, message.reason, game);
      listGames();
    } else {
      if (human) human.sent = false;
      status(message.message, true);
    }
    render();
  };
  ws.onclose = () => {
    if (ws === socket) socket = null;
  };
}

function showReplay(data) {
  stop();
  status("");
  game = emptyGame(data.size);
  Object.assign(game, { black: data.black, white: data.white, frames: data.frames });
  game.outcome = data.result ? `Result ${data.result}` : "";
  render();
}

async function load(request) {
  const response = await request;
  const data = await response.json();
  if (response.ok) showReplay(data);
  else status(data.detail, true);
}

async function listGames() {
  const names = await (await fetch("/api/games")).json();
  const items = names.map((name) => {
    const button = document.createElement("button");
    button.textContent = name.replace(/\.sgf$/, "");
    button.onclick = () => load(fetch(`/api/games/${name.split("/").map(encodeURIComponent).join("/")}`));
    const item = document.createElement("li");
    item.append(button);
    return item;
  });
  const empty = document.createElement("li");
  empty.textContent = "No saved games yet. Watch a match to make one.";
  $("#games").replaceChildren(...(items.length ? items : [empty]));
}

async function listBots() {
  const names = await (await fetch("/api/bots")).json();
  for (const select of document.querySelectorAll(".bots")) {
    select.replaceChildren(...names.map((name) => new Option(name, name)));
  }
  if (!names.length) status("No bot files found. Start the server with --bots <folder>.", true);
}

function route() {
  const links = [...document.querySelectorAll("nav a")];
  const view = links.find((a) => a.hash === location.hash)?.hash.slice(1) ?? "watch";
  for (const a of links) a.toggleAttribute("aria-current", false);
  links.find((a) => a.hash === `#${view}`).setAttribute("aria-current", "page");
  for (const panel of document.querySelectorAll("[data-view]")) panel.hidden = panel.dataset.view !== view;
  if (human && view !== "play") {
    stop();
    render();
  }
  if (view === "replay") listGames();
}

$("#watch-form").onsubmit = (event) => start(event, "watch");
$("#play-form").onsubmit = (event) => start(event, "play");
$("#pass").onclick = () => send({ move: game.size * game.size });
$("#resign").onclick = () => send({ resign: true });
$("#file").onchange = async ({ target }) => {
  if (target.files[0]) await load(fetch("/api/replay", { method: "POST", body: await target.files[0].text() }));
};
scrub.oninput = () => {
  game.following = false;
  go(Number(scrub.value));
};
for (const [id, to] of [["first", () => 0], ["back", () => game.index - 1], ["forward", () => game.index + 1], ["last", () => game.frames.length - 1]]) {
  $(`#${id}`).onclick = () => {
    game.following = false;
    go(to());
  };
}
$("#play").onclick = () => {
  game.following = !game.following;
  if (game.following && game.index === game.frames.length - 1 && !socket) game.index = 0;
  render();
};
$("#speed").onchange = setSpeed;
window.onhashchange = route;

setSpeed();
route();
listBots();
render();
