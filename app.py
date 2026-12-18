"""
Desert Dash - a simple interactive car racing game served by Flask.

Run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000

Controls: Left/Right arrows or A/D to steer, Up/Down (W/S) to speed up or slow down.
On touch screens use the on-screen buttons. Dodge traffic and grab fuel cans.
"""
import json
import os
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)

SCORES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scores.json")
_lock = threading.Lock()


def load_scores():
    try:
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_scores(scores):
    with open(SCORES_FILE, "w", encoding="utf-8") as f:
        json.dump(scores, f)


@app.get("/api/scores")
def get_scores():
    with _lock:
        return jsonify(load_scores())


@app.post("/api/scores")
def post_score():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()[:12] or "Driver"
    try:
        score = int(data.get("score", 0))
    except (TypeError, ValueError):
        return jsonify(error="score must be a number"), 400
    if score < 0 or score > 10_000_000:
        return jsonify(error="score out of range"), 400

    with _lock:
        scores = load_scores()
        scores.append({"name": name, "score": score})
        scores = sorted(scores, key=lambda s: s["score"], reverse=True)[:10]
        save_scores(scores)
    return jsonify(scores)


@app.get("/")
def index():
    return PAGE


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Desert Dash</title>
<style>
  :root {
    --sand: #e8c98a;
    --sand-dark: #d4ae68;
    --asphalt: #3a3f47;
    --paint: #f5f1e6;
    --red: #c8362b;
    --teal: #1f7a7a;
    --ink: #2b2118;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    background: var(--sand);
    color: var(--ink);
    font-family: Georgia, "Times New Roman", serif;
    display: flex;
    justify-content: center;
    align-items: flex-start;
    gap: 28px;
    padding: 24px 16px;
    flex-wrap: wrap;
  }
  h1 { margin: 0 0 4px; font-size: 2rem; letter-spacing: 0.01em; }
  .sub { margin: 0 0 14px; font-style: italic; }
  .stage { position: relative; width: 400px; max-width: 100%; }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    border: 4px solid var(--ink);
    background: var(--sand-dark);
    touch-action: none;
  }
  .hud {
    display: flex;
    justify-content: space-between;
    font-size: 1.05rem;
    margin-bottom: 8px;
    font-variant-numeric: tabular-nums;
  }
  .fuel {
    height: 10px;
    background: var(--sand-dark);
    border: 2px solid var(--ink);
    margin-bottom: 10px;
  }
  .fuel > div { height: 100%; width: 100%; background: var(--teal); transition: width 0.1s linear; }
  .fuel.low > div { background: var(--red); }

    position: absolute;
    inset: 4px;
    display: flex;

    flex-direction: column;

    justify-content: center;
    align-items: center;

    text-align: center;

    gap: 10px;
    padding: 24px;
    background: rgba(43, 33, 24, 0.82);
    color: var(--paint);

  }
  .overlay[hidden] { display: none; }
  .overlay h2 { margin: 0; font-size: 1.8rem; }
  .overlay p { margin: 0; line-height: 1.4; }
  button, input {

    font: inherit;
    padding: 10px 18px;
    border: 3px solid var(--ink);
    background: var(--paint);
    color: var(--ink);
  }
  button { cursor: pointer; font-weight: bold; }
  button:hover { background: #fff; }
  button:focus-visible, input:focus-visible { outline: 3px solid var(--teal); outline-offset: 2px; }
  input { width: 10em; text-align: center; }
  .touch { display: none; gap: 8px; margin-top: 10px; }
  .touch button { flex: 1; padding: 16px 0; font-size: 1.2rem; user-select: none; -webkit-user-select: none; }
  @media (pointer: coarse) { .touch { display: flex; } }
  aside { width: 240px; }
  aside h2 { margin: 0 0 8px; font-size: 1.2rem; }
  ol { margin: 0; padding-left: 1.4em; line-height: 1.7; }
  ol li span { float: right; font-variant-numeric: tabular-nums; }
  .empty { font-style: italic; }
</style>
</head>
<body>
  <main>
    <h1>Desert Dash</h1>
    <p class="sub">Dodge the traffic and grab fuel before the tank runs dry.</p>
    <div class="stage">
      <div class="hud">
        <span>Score <strong id="score">0</strong></span>
        <span>Speed <strong id="speed">0</strong> km/h</span>
      </div>
      <div class="fuel" id="fuelBar"><div id="fuelFill"></div></div>
      <canvas id="game" width="400" height="600" aria-label="Racing game"></canvas>

      <div class="overlay" id="startScreen">
        <h2>Ready to race?</h2>
        <p>Steer with the left and right arrow keys or A and D. Use up and down to change speed.</p>
        <button id="startBtn">Start race</button>
      </div>

      <div class="overlay" id="overScreen" hidden>
        <h2 id="overTitle">Crashed</h2>
        <p>You scored <strong id="finalScore">0</strong>.</p>
        <input id="nameInput" maxlength="12" placeholder="Your name" aria-label="Your name">
        <button id="saveBtn">Save score</button>
        <button id="againBtn">Race again</button>
      </div>

      <div class="touch">
        <button id="tLeft" aria-label="Steer left">&#9664;</button>
        <button id="tUp" aria-label="Speed up">&#9650;</button>
        <button id="tDown" aria-label="Slow down">&#9660;</button>
        <button id="tRight" aria-label="Steer right">&#9654;</button>
      </div>
    </div>
  </main>

  <aside>
    <h2>Top 10</h2>
    <ol id="board"><li class="empty">No scores yet.</li></ol>
  </aside>

<script>
(() => {
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;

  const ROAD_X = 40, ROAD_W = 320, LANES = 4, LANE_W = ROAD_W / LANES;
  const CAR_W = 38, CAR_H = 68;
  const MIN_SPEED = 3, MAX_SPEED = 14;

  const $ = id => document.getElementById(id);
  const scoreEl = $("score"), speedEl = $("speed");
  const fuelFill = $("fuelFill"), fuelBar = $("fuelBar");
  const startScreen = $("startScreen"), overScreen = $("overScreen");

  const keys = {};
  let state = null;
  let running = false;
  let lastTime = 0;

  function newState() {
    return {
      player: { x: ROAD_X + ROAD_W / 2 - CAR_W / 2, y: H - CAR_H - 30 },
      speed: 6,
      score: 0,
      fuel: 100,
      distance: 0,
      lineOffset: 0,
      cars: [],
      cans: [],
      spawnTimer: 0,
      canTimer: 0,
      scenery: Array.from({ length: 8 }, (_, i) => makeRock(i * 80)),
    };
  }

  function makeRock(y) {
    const left = Math.random() < 0.5;
    return {
      x: left ? Math.random() * (ROAD_X - 18) : ROAD_X + ROAD_W + 6 + Math.random() * (ROAD_X - 24),
      y: y - 40,
      r: 5 + Math.random() * 8,
    };
  }

  function laneX(lane, w) { return ROAD_X + lane * LANE_W + (LANE_W - w) / 2; }

  function spawnCar() {
    const lane = Math.floor(Math.random() * LANES);
    // avoid stacking cars right on top of each other
    if (state.cars.some(c => c.lane === lane && c.y < 120)) return;
    const palette = ["#e6b422", "#5b6b8c", "#8a5a44", "#d9d4c7", "#2f6f4f"];
    state.cars.push({
      lane,
      x: laneX(lane, CAR_W),
      y: -CAR_H - 10,
      speed: 2 + Math.random() * 3,
      color: palette[Math.floor(Math.random() * palette.length)],
    });
  }

  function spawnCan() {
    const lane = Math.floor(Math.random() * LANES);
    state.cans.push({ x: laneX(lane, 22), y: -30, w: 22, h: 28 });
  }

  // --- drawing -----------------------------------------------------------
  function drawCar(x, y, color, isPlayer) {
    ctx.fillStyle = "rgba(0,0,0,0.25)";
    ctx.fillRect(x + 4, y + 4, CAR_W, CAR_H);
    ctx.fillStyle = color;
    ctx.fillRect(x, y, CAR_W, CAR_H);
    ctx.fillStyle = "rgba(255,255,255,0.18)";
    ctx.fillRect(x, y + CAR_H * 0.45, CAR_W, 3);
    // windscreen and rear window
    ctx.fillStyle = "#1c2430";
    ctx.fillRect(x + 6, y + (isPlayer ? 12 : CAR_H - 28), CAR_W - 12, 16);
    ctx.fillRect(x + 8, y + (isPlayer ? CAR_H - 20 : 8), CAR_W - 16, 10);
    // wheels
    ctx.fillStyle = "#111";
    [[-3, 8], [CAR_W - 3, 8], [-3, CAR_H - 20], [CAR_W - 3, CAR_H - 20]].forEach(([dx, dy]) => {
      ctx.fillRect(x + dx, y + dy, 6, 14);
    });
    if (isPlayer) {
      ctx.fillStyle = "#f5f1e6";
      ctx.fillRect(x + CAR_W / 2 - 2, y, 4, CAR_H);
    }
  }

  function drawCan(c) {
    ctx.fillStyle = "#1f7a7a";
    ctx.fillRect(c.x, c.y, c.w, c.h);
    ctx.fillStyle = "#f5f1e6";
    ctx.fillRect(c.x + 4, c.y - 5, 8, 5);
    ctx.fillRect(c.x + 5, c.y + 9, c.w - 10, 3);
    ctx.fillRect(c.x + 9, c.y + 5, 3, c.h - 10);
  }

  function draw() {
    // desert
    ctx.fillStyle = "#d4ae68";
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#b8924f";
    state.scenery.forEach(r => {
      ctx.beginPath();
      ctx.arc(r.x + r.r, r.y, r.r, 0, Math.PI * 2);
      ctx.fill();
    });

    // road
    ctx.fillStyle = "#3a3f47";
    ctx.fillRect(ROAD_X, 0, ROAD_W, H);
    ctx.fillStyle = "#f5f1e6";
    ctx.fillRect(ROAD_X - 5, 0, 5, H);
    ctx.fillRect(ROAD_X + ROAD_W, 0, 5, H);

    // dashed lane lines
    for (let i = 1; i < LANES; i++) {
      for (let y = -60 + state.lineOffset; y < H; y += 60) {
        ctx.fillRect(ROAD_X + i * LANE_W - 2, y, 4, 30);
      }
    }

    state.cans.forEach(drawCan);
    state.cars.forEach(c => drawCar(c.x, c.y, c.color, false));
    drawCar(state.player.x, state.player.y, "#c8362b", true);
  }

  // --- game logic --------------------------------------------------------
  function overlaps(a, b, pad) {
    return a.x + pad < b.x + b.w - pad && a.x + a.w - pad > b.x + pad &&
           a.y + pad < b.y + b.h - pad && a.y + a.h - pad > b.y + pad;
  }

  function update(dt) {
    const s = state, p = s.player;

    // input
    const steer = (keys.left ? -1 : 0) + (keys.right ? 1 : 0);
    p.x += steer * 5.5 * dt;
    p.x = Math.max(ROAD_X + 2, Math.min(ROAD_X + ROAD_W - CAR_W - 2, p.x));
    if (keys.up) s.speed = Math.min(MAX_SPEED, s.speed + 0.12 * dt);
    if (keys.down) s.speed = Math.max(MIN_SPEED, s.speed - 0.18 * dt);

    // world scroll
    s.lineOffset = (s.lineOffset + s.speed * dt) % 60;
    s.scenery.forEach(r => { r.y += s.speed * dt; });
    s.scenery = s.scenery.map(r => r.y > H + 20 ? makeRock(0) : r);

    // spawning (faster speed means more traffic)
    s.spawnTimer -= dt * s.speed;
    if (s.spawnTimer <= 0) { spawnCar(); s.spawnTimer = 70 + Math.random() * 90; }
    s.canTimer -= dt * s.speed;
    if (s.canTimer <= 0) { spawnCan(); s.canTimer = 700 + Math.random() * 500; }

    // move traffic (relative speed to the player)
    s.cars.forEach(c => { c.y += (s.speed - c.speed * 0.6) * dt; });
    s.cars = s.cars.filter(c => c.y < H + 100 && c.y > -300);
    s.cans.forEach(c => { c.y += s.speed * dt; });
    s.cans = s.cans.filter(c => c.y < H + 40);

    // collisions
    const pb = { x: p.x, y: p.y, w: CAR_W, h: CAR_H };
    for (const c of s.cars) {
      if (overlaps(pb, { x: c.x, y: c.y, w: CAR_W, h: CAR_H }, 4)) return gameOver("Crashed");
    }
    s.cans = s.cans.filter(c => {
      if (overlaps(pb, c, 0)) { s.fuel = Math.min(100, s.fuel + 30); s.score += 50; return false; }
      return true;
    });

    // fuel and score
    s.fuel -= (0.018 + s.speed * 0.0035) * dt;
    s.distance += s.speed * dt;
    s.score += (s.speed * dt) / 6;
    if (s.fuel <= 0) return gameOver("Out of fuel");

    // keep cars drifting back into their lane x after lane change (cosmetic)
    scoreEl.textContent = Math.floor(s.score);
    speedEl.textContent = Math.round(s.speed * 14);
    fuelFill.style.width = Math.max(0, s.fuel) + "%";
    fuelBar.classList.toggle("low", s.fuel < 25);
  }

  function loop(t) {
    if (!running) return;
    const dt = Math.min(2.5, (t - lastTime) / 16.667);
    lastTime = t;
    update(dt);
    if (running) { draw(); requestAnimationFrame(loop); }
  }

  function startGame() {
    state = newState();
    scoreEl.textContent = "0";
    startScreen.hidden = true;
    overScreen.hidden = true;
    running = true;
    lastTime = performance.now();
    requestAnimationFrame(loop);
  }

  function gameOver(reason) {
    running = false;
    draw();
    $("overTitle").textContent = reason;
    $("finalScore").textContent = Math.floor(state.score);
    $("saveBtn").disabled = false;
    $("saveBtn").textContent = "Save score";
    overScreen.hidden = false;
    $("nameInput").focus();
  }

  // --- leaderboard (Flask API) ------------------------------------------
  function renderBoard(scores) {
    const ol = $("board");
    ol.innerHTML = "";
    if (!scores.length) {
      ol.innerHTML = '<li class="empty">No scores yet.</li>';
      return;
    }
    scores.forEach(s => {
      const li = document.createElement("li");
      li.textContent = s.name;
      const span = document.createElement("span");
      span.textContent = s.score;
      li.appendChild(span);
      ol.appendChild(li);
    });
  }

  async function loadBoard() {
    try {
      const res = await fetch("/api/scores");
      renderBoard(await res.json());
    } catch (e) { /* leaderboard is optional */ }
  }

  async function saveScore() {
    const btn = $("saveBtn");
    btn.disabled = true;
    try {
      const res = await fetch("/api/scores", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: $("nameInput").value, score: Math.floor(state.score) }),
      });
      if (!res.ok) throw new Error("save failed");
      renderBoard(await res.json());
      btn.textContent = "Saved";
    } catch (e) {
      btn.disabled = false;
      btn.textContent = "Save failed - try again";
    }
  }

  // --- input -------------------------------------------------------------
  const keyMap = {
    ArrowLeft: "left", a: "left", A: "left",
    ArrowRight: "right", d: "right", D: "right",
    ArrowUp: "up", w: "up", W: "up",
    ArrowDown: "down", s: "down", S: "down",
  };
  window.addEventListener("keydown", e => {
    if (e.target.tagName === "INPUT") return;
    const k = keyMap[e.key];
    if (k) { keys[k] = true; e.preventDefault(); }
  });
  window.addEventListener("keyup", e => {
    const k = keyMap[e.key];
    if (k) keys[k] = false;
  });

  [["tLeft", "left"], ["tRight", "right"], ["tUp", "up"], ["tDown", "down"]].forEach(([id, k]) => {
    const el = $(id);
    const on = e => { keys[k] = true; e.preventDefault(); };
    const off = e => { keys[k] = false; e.preventDefault(); };
    el.addEventListener("pointerdown", on);
    el.addEventListener("pointerup", off);
    el.addEventListener("pointerleave", off);
    el.addEventListener("pointercancel", off);
  });

  $("startBtn").addEventListener("click", startGame);
  $("againBtn").addEventListener("click", startGame);
  $("saveBtn").addEventListener("click", saveScore);

  // idle preview behind the start screen
  state = newState();
  draw();
  loadBoard();
})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5500, debug=False)

