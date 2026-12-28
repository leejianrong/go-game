// Draws a position as SVG. Rules live on the server; this only renders strings of ".XO".
const NS = "http://www.w3.org/2000/svg";
const COLUMNS = "ABCDEFGHJKLMNOPQRST";

export function el(tag, attrs = {}, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  parent?.append(node);
  return node;
}

function gradient(defs, id, inner, outer) {
  const g = el("radialGradient", { id, cx: "0.35", cy: "0.3", r: "0.75" }, defs);
  el("stop", { offset: "0", "stop-color": inner }, g);
  el("stop", { offset: "1", "stop-color": outer }, g);
}

export function drawBoard(svg, size, frame, input = null) {
  svg.replaceChildren();
  svg.setAttribute("viewBox", `-1 -1 ${size + 1} ${size + 1}`);
  svg.dataset.board = frame?.board ?? ".".repeat(size * size);
  const defs = el("defs", {}, svg);
  gradient(defs, "slate", "#59666d", "#0e1417");
  gradient(defs, "shell", "#ffffff", "#ddd7c6");

  for (let i = 0; i < size; i++) {
    el("line", { class: "grid", x1: 0, y1: i, x2: size - 1, y2: i }, svg);
    el("line", { class: "grid", x1: i, y1: 0, x2: i, y2: size - 1 }, svg);
    el("text", { class: "coord", x: i, y: -0.72 }, svg).textContent = COLUMNS[i];
    el("text", { class: "coord", x: -0.72, y: i }, svg).textContent = size - i;
  }
  if (size >= 9) {
    const edge = size >= 13 ? 3 : 2;
    const middle = (size - 1) / 2;
    const marks = [edge, middle, size - 1 - edge].filter(Number.isInteger);
    for (const x of marks)
      for (const y of marks)
        if (size === 19 || (x === middle) === (y === middle))
          el("circle", { class: "star", cx: x, cy: y, r: 0.09 }, svg);
  }
  if (!frame) return;
  [...frame.board].forEach((stone, point) => {
    if (stone === ".") return;
    const cx = point % size;
    const cy = Math.floor(point / size);
    el("circle", { class: stone === "X" ? "black-stone" : "white-stone", cx, cy, r: 0.47 }, svg);
  });
  if (frame.move !== null && frame.move < size * size) {
    el("circle", { class: "last", cx: frame.move % size, cy: Math.floor(frame.move / size), r: 0.2 }, svg);
  }
  if (input) addTargets(svg, size, frame, input);
}

// One focusable point for the whole board: arrow keys move it, Enter or a click plays.
function addTargets(svg, size, frame, { color, cursor, play, moveCursor }) {
  const targets = [];
  for (let point = 0; point < size * size; point++) {
    const cx = point % size;
    const cy = Math.floor(point / size);
    const open = frame.board[point] === ".";
    const target = el(
      "circle",
      {
        class: `target ${color}${open ? " open" : ""}`,
        cx,
        cy,
        r: 0.47,
        role: "button",
        tabindex: point === cursor ? 0 : -1,
        "data-point": point,
        "aria-label": `${pointName(point, size)}${open ? "" : " (occupied)"}`,
      },
      svg,
    );
    target.onclick = () => play(point);
    target.onkeydown = (event) => {
      const next = {
        ArrowLeft: cx > 0 && point - 1,
        ArrowRight: cx < size - 1 && point + 1,
        ArrowUp: cy > 0 && point - size,
        ArrowDown: cy < size - 1 && point + size,
      }[event.key];
      if (next !== undefined) {
        event.preventDefault();
        if (next !== false) {
          moveCursor(next);
          targets[next].setAttribute("tabindex", 0);
          target.setAttribute("tabindex", -1);
          targets[next].focus();
        }
      } else if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        play(point);
      }
    };
    targets.push(target);
  }
}

export function pointName(move, size) {
  if (move === size * size) return "pass";
  return COLUMNS[move % size] + (size - Math.floor(move / size));
}

// The game tape: stone balance as a line (up is Black), captures as bars, the shown move as a cursor.
export function drawTape(svg, frames, index) {
  svg.replaceChildren();
  const width = Math.max(frames.length - 1, 1);
  const balance = frames.map((f) => f.board.split("X").length - f.board.split("O").length);
  const reach = Math.max(4, ...balance.map(Math.abs));
  svg.setAttribute("viewBox", `0 -50 ${width} 100`);
  el("line", { class: "zero", x1: 0, y1: 0, x2: width, y2: 0 }, svg);
  for (let i = 1; i < frames.length; i++) {
    for (const [color, sign] of [["black", -1], ["white", 1]]) {
      const taken = frames[i].captures[color] - frames[i - 1].captures[color];
      if (taken > 0) {
        const height = Math.min(46, 8 + taken * 5);
        el("line", { class: `by-${color}`, x1: i, x2: i, y1: sign * 48, y2: sign * (48 - height) }, svg);
      }
    }
  }
  el("polyline", { class: "lead", points: balance.map((b, i) => `${i},${(-b / reach) * 40}`).join(" ") }, svg);
  el("line", { class: "cursor", x1: index, x2: index, y1: -50, y2: 50 }, svg);
}
