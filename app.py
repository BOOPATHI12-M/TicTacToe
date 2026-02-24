import os
import random
import string

from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "tictactoe-secret-key")

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="gevent",          # Required for Render (no threading)
    ping_timeout=60,
    ping_interval=25,
)

rooms = {}

# ---------------------------------------------------------------------------
# HTML TEMPLATE
# ---------------------------------------------------------------------------
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0f172a">
<title>Online Tic Tac Toe</title>
<script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --pink: #f472b6;
    --blue: #60a5fa;
    --indigo: #6366f1;
    --purple: #8b5cf6;
    --surface: #1e293b;
    --bg: #0f172a;
    --border: #334155;
    --muted: #64748b;
    --cell-size: min(28vw, 110px);
    --cell-font: min(11vw, 44px);
    --safe-bottom: env(safe-area-inset-bottom, 0px);
    --safe-top: env(safe-area-inset-top, 0px);
  }

  html, body {
    height: 100%;
    -webkit-text-size-adjust: 100%;
    -webkit-tap-highlight-color: transparent;
  }

  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    text-align: center;
    background: var(--bg);
    color: white;
    min-height: 100dvh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: calc(var(--safe-top) + 12px) 16px calc(var(--safe-bottom) + 12px);
    overflow-x: hidden;
  }

  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background:
      radial-gradient(ellipse at 20% 50%, rgba(99,102,241,0.15) 0%, transparent 60%),
      radial-gradient(ellipse at 80% 20%, rgba(236,72,153,0.15) 0%, transparent 60%);
    pointer-events: none;
    z-index: 0;
  }

  .container {
    position: relative;
    z-index: 1;
    width: 100%;
    max-width: 480px;
  }

  /* ── HEADER ── */
  h1 {
    font-size: clamp(1.5rem, 6vw, 2rem);
    font-weight: 800;
    background: linear-gradient(135deg, #818cf8, #ec4899);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 4px;
    animation: fadeDown 0.6s ease both;
    line-height: 1.2;
  }

  .subtitle {
    color: var(--muted);
    font-size: clamp(0.75rem, 3vw, 0.9rem);
    margin-bottom: 20px;
    animation: fadeDown 0.6s 0.1s ease both;
  }

  /* ── LOBBY ── */
  #lobby {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: clamp(20px, 5vw, 28px);
    animation: fadeUp 0.5s ease both;
  }

  #lobby h2 {
    color: #94a3b8;
    margin-bottom: 16px;
    font-size: 0.85rem;
    letter-spacing: 1px;
    text-transform: uppercase;
  }

  .input-row {
    display: flex;
    gap: 8px;
    margin-bottom: 12px;
  }

  input {
    flex: 1;
    padding: 14px 16px;
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    color: white;
    font-size: 16px; /* prevents iOS zoom */
    outline: none;
    transition: border-color 0.2s;
    text-transform: uppercase;
    letter-spacing: 3px;
    min-height: 52px;
    -webkit-appearance: none;
  }

  input:focus { border-color: var(--indigo); }
  input::placeholder { text-transform: none; letter-spacing: 0; color: #475569; }

  button {
    padding: 14px 20px;
    border: none;
    border-radius: 12px;
    font-size: 1rem;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s;
    position: relative;
    overflow: hidden;
    min-height: 52px;
    min-width: 52px;
    -webkit-appearance: none;
    touch-action: manipulation;
  }

  button::after {
    content: '';
    position: absolute;
    inset: 0;
    background: rgba(255,255,255,0.15);
    opacity: 0;
    transition: opacity 0.2s;
  }

  @media (hover: hover) { button:hover::after { opacity: 1; } }
  button:active { transform: scale(0.95); }

  .btn-create {
    background: linear-gradient(135deg, var(--indigo), var(--purple));
    color: white;
    width: 100%;
    padding: 16px;
    margin-top: 4px;
    letter-spacing: 0.5px;
    border-radius: 14px;
  }

  .btn-join {
    background: linear-gradient(135deg, #0ea5e9, var(--indigo));
    color: white;
    white-space: nowrap;
  }

  .divider {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 16px 0;
    color: #475569;
    font-size: 0.85rem;
  }

  .divider::before, .divider::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
  }

  /* ── ROOM INFO BOX ── */
  #roomInfo {
    background: var(--bg);
    border: 1px dashed var(--indigo);
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 14px;
    color: #a5b4fc;
    font-size: 0.85rem;
    display: none;
    animation: pulse-border 2s infinite;
  }

  .code-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    margin-top: 8px;
    flex-wrap: wrap;
  }

  #roomInfo .code {
    font-size: clamp(1.3rem, 5vw, 1.6rem);
    font-weight: 800;
    letter-spacing: 5px;
    color: #818cf8;
  }

  .btn-copy, .btn-share-btn {
    background: rgba(99,102,241,0.2);
    color: #818cf8;
    border: 1px solid rgba(99,102,241,0.4);
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 0.8rem;
    min-height: 36px;
    font-weight: 600;
    cursor: pointer;
    touch-action: manipulation;
  }

  .btn-share-btn { display: none; }

  #joinLinkWrap {
    display: none;
    margin-top: 10px;
    word-break: break-all;
  }

  #joinLink {
    color: #818cf8;
    font-size: 0.72rem;
    text-decoration: underline;
    opacity: 0.8;
  }

  /* ── GAME AREA ── */
  #game { display: none; animation: fadeUp 0.5s ease both; }

  .player-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 50px;
    padding: 8px 20px;
    margin-bottom: 16px;
    font-size: clamp(0.85rem, 3.5vw, 1rem);
    font-weight: 600;
  }

  .symbol-x { color: var(--pink); }
  .symbol-o { color: var(--blue); }

  /* ── TURN INDICATOR ── */
  .turn-indicator {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: clamp(10px, 4vw, 20px);
    margin-bottom: 14px;
  }

  .turn-player {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    padding: clamp(6px, 2vw, 8px) clamp(12px, 3vw, 16px);
    border-radius: 12px;
    border: 2px solid transparent;
    transition: all 0.3s;
    font-size: clamp(0.7rem, 2.5vw, 0.85rem);
    color: var(--muted);
    min-width: 80px;
  }

  .turn-player .sym { font-size: clamp(1.4rem, 6vw, 1.8rem); }
  .turn-player.active { border-color: currentColor; background: rgba(255,255,255,0.05); }
  .turn-player.active.x-player { color: var(--pink); }
  .turn-player.active.o-player { color: var(--blue); }

  /* ── BOARD ── */
  #board {
    display: grid;
    grid-template-columns: repeat(3, var(--cell-size));
    gap: clamp(8px, 2.5vw, 12px);
    justify-content: center;
    margin: 0 auto 16px;
  }

  .cell {
    width: var(--cell-size);
    height: var(--cell-size);
    background: var(--surface);
    border: 2px solid var(--border);
    font-size: var(--cell-font);
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    border-radius: clamp(10px, 3vw, 16px);
    transition: border-color 0.2s, transform 0.15s, background 0.2s;
    user-select: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
  }

  @media (hover: hover) {
    .cell:hover:empty {
      background: #263148;
      border-color: var(--indigo);
      transform: scale(1.05);
    }
  }

  .cell:active:empty { transform: scale(0.94); }

  .cell.x { color: var(--pink); border-color: var(--pink); animation: pop 0.35s cubic-bezier(.36,.07,.19,.97); }
  .cell.o { color: var(--blue); border-color: var(--blue); animation: pop 0.35s cubic-bezier(.36,.07,.19,.97); }
  .cell.win { animation: winPulse 0.6s ease infinite alternate; }
  .cell.x.win { background: rgba(244,114,182,0.18); box-shadow: 0 0 20px rgba(244,114,182,0.4); }
  .cell.o.win { background: rgba(96,165,250,0.18); box-shadow: 0 0 20px rgba(96,165,250,0.4); }

  /* ── STATUS BAR ── */
  #statusBar {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 50px;
    padding: 10px 24px;
    display: inline-block;
    font-size: clamp(0.85rem, 3.5vw, 1rem);
    font-weight: 600;
    min-width: clamp(160px, 60vw, 220px);
    transition: all 0.3s;
  }

  #statusBar.your-turn {
    border-color: var(--indigo);
    background: rgba(99,102,241,0.15);
    animation: statusPulse 1.5s ease infinite;
  }

  #statusBar.waiting { animation: waitingPulse 1.5s ease infinite; }

  /* ── WIN OVERLAY ── */
  #overlay {
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,0.75);
    z-index: 100;
    align-items: center;
    justify-content: center;
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    animation: fadeIn 0.3s ease;
    padding: 20px;
  }

  #overlay.show { display: flex; }

  .overlay-box {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 24px;
    padding: clamp(28px, 7vw, 44px) clamp(24px, 8vw, 50px);
    text-align: center;
    animation: popIn 0.4s cubic-bezier(.36,.07,.19,.97) both;
    width: 100%;
    max-width: 360px;
  }

  .overlay-box .trophy { font-size: clamp(3rem, 12vw, 4rem); margin-bottom: 10px; }
  .overlay-box h2 { font-size: clamp(1.4rem, 6vw, 1.8rem); margin-bottom: 8px; }
  .overlay-box p { color: #94a3b8; margin-bottom: 22px; font-size: clamp(0.85rem, 3.5vw, 1rem); }

  .btn-play-again {
    background: linear-gradient(135deg, var(--indigo), #ec4899);
    color: white;
    padding: 14px 32px;
    border-radius: 50px;
    font-size: 1rem;
    width: 100%;
    max-width: 220px;
  }

  /* ── TOAST ── */
  #toast {
    position: fixed;
    bottom: calc(var(--safe-bottom) + 24px);
    left: 50%;
    transform: translateX(-50%) translateY(120px);
    background: #ef4444;
    color: white;
    padding: 12px 24px;
    border-radius: 50px;
    font-weight: 600;
    font-size: 0.9rem;
    transition: transform 0.4s cubic-bezier(.36,.07,.19,.97);
    z-index: 200;
    white-space: nowrap;
    max-width: calc(100vw - 40px);
    text-align: center;
  }

  #toast.show { transform: translateX(-50%) translateY(0); }

  /* ── ANIMATIONS ── */
  @keyframes fadeDown { from { opacity:0; transform:translateY(-16px); } to { opacity:1; transform:none; } }
  @keyframes fadeUp   { from { opacity:0; transform:translateY(16px);  } to { opacity:1; transform:none; } }
  @keyframes fadeIn   { from { opacity:0; } to { opacity:1; } }

  @keyframes pop {
    0%   { transform: scale(0.4) rotate(-12deg); opacity: 0.3; }
    65%  { transform: scale(1.18) rotate(4deg); }
    100% { transform: scale(1) rotate(0deg); opacity: 1; }
  }

  @keyframes winPulse {
    from { transform: scale(1); }
    to   { transform: scale(1.08); }
  }

  @keyframes popIn {
    0%   { transform: scale(0.7) translateY(40px); opacity: 0; }
    70%  { transform: scale(1.04); }
    100% { transform: scale(1); opacity: 1; }
  }

  @keyframes statusPulse {
    0%, 100% { box-shadow: 0 0 0 0 rgba(99,102,241,0.5); }
    50%       { box-shadow: 0 0 0 8px rgba(99,102,241,0); }
  }

  @keyframes waitingPulse {
    0%, 100% { opacity: 1; }
    50%       { opacity: 0.45; }
  }

  @keyframes pulse-border {
    0%, 100% { border-color: var(--indigo); }
    50%       { border-color: #a78bfa; }
  }

  /* ── RESPONSIVE ── */
  @media (max-height: 650px) {
    h1 { font-size: 1.3rem; margin-bottom: 2px; }
    .subtitle { margin-bottom: 12px; font-size: 0.75rem; }
    #lobby { padding: 16px; }
    .player-badge { margin-bottom: 10px; }
    .turn-indicator { margin-bottom: 10px; }
    #board { gap: 8px; margin-bottom: 12px; }
  }

  @media (max-width: 360px) {
    :root { --cell-size: 26vw; --cell-font: 10vw; }
    .turn-player { min-width: 70px; }
  }
</style>
</head>
<body>

<div class="container">
  <h1>⚔️ Tic Tac Toe</h1>
  <p class="subtitle">Real-time multiplayer · Two players · One winner</p>

  <!-- LOBBY -->
  <div id="lobby">
    <h2>Join or Create</h2>
    <button class="btn-create" onclick="createRoom()">✨ Create New Room</button>
    <div class="divider">or join existing</div>
    <div class="input-row">
      <input id="roomInput" placeholder="Room code" maxlength="6"
             autocomplete="off" autocorrect="off" spellcheck="false">
      <button class="btn-join" onclick="joinRoom()">Join</button>
    </div>
    <div id="roomInfo">
      Share this link with your friend:
      <div class="code-row">
        <span class="code" id="roomCode"></span>
        <button class="btn-copy" onclick="copyLink()">🔗 Copy Link</button>
        <button class="btn-share-btn" id="btnShare" onclick="shareLink()">📤 Share</button>
      </div>
      <div id="joinLinkWrap">
        <a id="joinLink" href="#" target="_blank"></a>
      </div>
    </div>
  </div>

  <!-- GAME -->
  <div id="game">
    <div class="player-badge" id="playerBadge"></div>
    <div class="turn-indicator">
      <div class="turn-player x-player" id="xIndicator">
        <span class="sym">✗</span> Player X
      </div>
      <div style="color:#475569; font-size:0.75rem; font-weight:700;">VS</div>
      <div class="turn-player o-player" id="oIndicator">
        <span class="sym">○</span> Player O
      </div>
    </div>
    <div id="board"></div>
    <div id="statusBar">Waiting...</div>
  </div>
</div>

<!-- WIN OVERLAY -->
<div id="overlay">
  <div class="overlay-box">
    <div class="trophy" id="overlayIcon"></div>
    <h2 id="overlayTitle"></h2>
    <p id="overlaySubtitle"></p>
    <button class="btn-play-again" onclick="resetGame()">Play Again</button>
  </div>
</div>

<!-- TOAST -->
<div id="toast"></div>

<script>
// ── Auto-join room passed via URL (e.g. /join/ABC123) ──
const AUTO_JOIN_ROOM = "{{ auto_join_room }}";

// Show native Share button on supported devices
if (navigator.share) {
  document.getElementById("btnShare").style.display = "inline-flex";
}

// ── Build board ──
const boardDiv = document.getElementById("board");
for (let i = 0; i < 9; i++) {
  const cell = document.createElement("div");
  cell.className = "cell";
  cell.dataset.index = i;
  cell.addEventListener("click", () => move(i));
  cell.addEventListener("touchend", (e) => { e.preventDefault(); move(i); }, { passive: false });
  boardDiv.appendChild(cell);
}

// ── Socket ──
const socket = io({ transports: ["websocket", "polling"] });
let room = "";
let mySymbol = "";

// Auto-join if opened via share link
if (AUTO_JOIN_ROOM) {
  document.getElementById("roomInput").value = AUTO_JOIN_ROOM;
  socket.on("connect", () => {
    socket.emit("join", { room: AUTO_JOIN_ROOM });
  });
}

// ── Helpers ──
function showToast(msg, color = "#ef4444") {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.style.background = color;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 3000);
}

function getJoinLink() {
  const code = document.getElementById("roomCode").textContent;
  return `${window.location.origin}/join/${code}`;
}

function copyLink() {
  const link = getJoinLink();
  if (navigator.clipboard) {
    navigator.clipboard.writeText(link)
      .then(() => showToast("Link copied! ✓", "#10b981"))
      .catch(() => fallbackCopy(link));
  } else {
    fallbackCopy(link);
  }
}

function fallbackCopy(text) {
  const el = document.createElement("textarea");
  el.value = text;
  el.style.position = "fixed";
  el.style.opacity = "0";
  document.body.appendChild(el);
  el.focus();
  el.select();
  try { document.execCommand("copy"); showToast("Link copied! ✓", "#10b981"); }
  catch { showToast("Copy failed — share the link manually"); }
  document.body.removeChild(el);
}

function shareLink() {
  const link = getJoinLink();
  const code = document.getElementById("roomCode").textContent;
  navigator.share?.({
    title: "Join my Tic Tac Toe game!",
    text: `Play Tic Tac Toe with me! Room code: ${code}`,
    url: link
  }).catch(() => {});
}

function createRoom() { socket.emit("create_room"); }

function joinRoom() {
  const code = document.getElementById("roomInput").value.trim().toUpperCase();
  if (!code) { showToast("Please enter a room code"); return; }
  socket.emit("join", { room: code });
}

function move(pos) {
  if (!room || !mySymbol) return;
  socket.emit("move", { room, pos, player: mySymbol });
}

function setTurnIndicator(turn) {
  document.getElementById("xIndicator").classList.toggle("active", turn === "X");
  document.getElementById("oIndicator").classList.toggle("active", turn === "O");
  const bar = document.getElementById("statusBar");
  if (turn === mySymbol) {
    bar.textContent = "🎯 Your turn!";
    bar.className = "your-turn";
  } else {
    bar.textContent = "⏳ Opponent's turn";
    bar.className = "";
  }
}

function updateBoard(board) {
  document.querySelectorAll(".cell").forEach((c, i) => {
    const val = board[i];
    const display = val === "X" ? "✗" : val === "O" ? "○" : "";
    if (display && c.textContent !== display) {
      c.textContent = display;
      c.className = "cell " + val.toLowerCase();
    } else if (!val) {
      c.textContent = "";
      c.className = "cell";
    }
  });
}

function highlightWin(board, winner) {
  const WIN = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
  const cells = document.querySelectorAll(".cell");
  WIN.forEach(combo => {
    if (combo.every(i => board[i] === winner))
      combo.forEach(i => cells[i].classList.add("win"));
  });
}

function showOverlay(icon, title, subtitle) {
  document.getElementById("overlayIcon").textContent = icon;
  document.getElementById("overlayTitle").textContent = title;
  document.getElementById("overlaySubtitle").textContent = subtitle;
  document.getElementById("overlay").classList.add("show");
}

function resetGame() {
  document.getElementById("overlay").classList.remove("show");
  document.querySelectorAll(".cell").forEach(c => { c.textContent = ""; c.className = "cell"; });
  document.getElementById("statusBar").textContent = "Waiting...";
  socket.emit("join", { room });
}

// ── Socket Events ──

socket.on("room_created", (data) => {
  room = data.room;
  document.getElementById("roomInput").value = room;
  document.getElementById("roomCode").textContent = room;
  const link = getJoinLink();
  const linkEl = document.getElementById("joinLink");
  linkEl.href = link;
  linkEl.textContent = link;
  document.getElementById("joinLinkWrap").style.display = "block";
  document.getElementById("roomInfo").style.display = "block";
});

socket.on("player_assigned", (data) => {
  mySymbol = data.symbol;
  room = room || AUTO_JOIN_ROOM; // ensure room is set for auto-join
  document.getElementById("lobby").style.display = "none";
  document.getElementById("game").style.display = "block";
  const badge = document.getElementById("playerBadge");
  badge.innerHTML = mySymbol === "X"
    ? `You are <span class="symbol-x" style="margin-left:6px;font-size:1.2rem;">✗ X</span>`
    : `You are <span class="symbol-o" style="margin-left:6px;font-size:1.2rem;">○ O</span>`;
  const bar = document.getElementById("statusBar");
  bar.className = "waiting";
  bar.textContent = "⏳ Waiting for opponent…";
});

socket.on("update", (data) => {
  // Also update room variable from server data if available
  if (data.room) room = data.room;
  updateBoard(data.board);
  setTurnIndicator(data.turn);
});

socket.on("game_over", (data) => {
  updateBoard(data.board);
  document.getElementById("statusBar").className = "";
  if (data.winner === "Draw") {
    showOverlay("🤝", "It's a Draw!", "Nobody wins this time.");
  } else {
    highlightWin(data.board, data.winner);
    const iWon = data.winner === mySymbol;
    showOverlay(
      iWon ? "🏆" : "😔",
      iWon ? "You Win!" : "You Lose!",
      iWon ? `Congratulations, Player ${data.winner}!` : `Player ${data.winner} wins.`
    );
  }
});

socket.on("room_full", () => showToast("Room is full! (2 players max)"));
socket.on("status", (data) => {
  document.getElementById("statusBar").textContent = data.message;
  if (data.message.toLowerCase().includes("not found")) {
    showToast("Room not found — check the code!", "#f59e0b");
  }
});

socket.on("disconnect", () => {
  showToast("Connection lost. Reconnecting…", "#f59e0b");
});

socket.on("connect", () => {
  if (room && mySymbol) {
    showToast("Reconnected!", "#10b981");
  }
});
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# GAME LOGIC
# ---------------------------------------------------------------------------
WIN_COMBOS = [
    [0,1,2],[3,4,5],[6,7,8],
    [0,3,6],[1,4,7],[2,5,8],
    [0,4,8],[2,4,6]
]

def check_winner(board, player):
    return any(all(board[i] == player for i in combo) for combo in WIN_COMBOS)

def generate_room_code(length=6):
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choice(chars) for _ in range(length))
        if code not in rooms:
            return code

# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template_string(HTML, auto_join_room="")

@app.route("/join/<room_code>")
def join_via_link(room_code):
    """Direct join link — e.g. https://yourapp.onrender.com/join/ABC123"""
    return render_template_string(HTML, auto_join_room=room_code.upper())

# ---------------------------------------------------------------------------
# SOCKET EVENTS
# ---------------------------------------------------------------------------
@socketio.on("create_room")
def on_create_room():
    room = generate_room_code()
    sid = request.sid
    rooms[room] = {
        "board": [""] * 9,
        "turn": "X",
        "players": {sid: "X"},   # creator is always X
    }
    join_room(room)
    emit("room_created", {"room": room})
    emit("player_assigned", {"symbol": "X"})
    emit("update", {"board": rooms[room]["board"], "turn": rooms[room]["turn"], "room": room})


@socketio.on("join")
def on_join(data):
    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip().upper()
    if not room:
        emit("status", {"message": "Please enter a valid room code."})
        return

    sid = request.sid

    if room not in rooms:
        emit("status", {"message": "Room not found. Ask your friend to create a room first."})
        return

    game = rooms[room]

    # Already in room (creator refreshing or reconnecting)
    if sid in game["players"]:
        emit("update", {"board": game["board"], "turn": game["turn"], "room": room})
        return

    if len(game["players"]) >= 2:
        emit("room_full")
        return

    symbol = "X" if "X" not in game["players"].values() else "O"
    game["players"][sid] = symbol

    join_room(room)
    emit("player_assigned", {"symbol": symbol})
    emit("update", {"board": game["board"], "turn": game["turn"], "room": room}, to=room)


@socketio.on("move")
def on_move(data):
    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip().upper()
    pos  = data.get("pos")
    sid  = request.sid

    if not room or not isinstance(pos, int) or not (0 <= pos <= 8):
        return

    game = rooms.get(room)
    if not game:
        return

    player = game["players"].get(sid)
    if not player or player != game["turn"] or game["board"][pos] != "":
        return

    game["board"][pos] = player

    if check_winner(game["board"], player):
        emit("game_over", {"board": game["board"], "winner": player}, to=room)
        rooms.pop(room, None)
        return

    if "" not in game["board"]:
        emit("game_over", {"board": game["board"], "winner": "Draw"}, to=room)
        rooms.pop(room, None)
        return

    game["turn"] = "O" if player == "X" else "X"
    emit("update", {"board": game["board"], "turn": game["turn"], "room": room}, to=room)


@socketio.on("disconnect")
def on_disconnect():
    sid = request.sid
    for room_code, game in list(rooms.items()):
        if sid in game["players"]:
            emit("status", {"message": "Opponent disconnected. Game over."}, to=room_code)
            rooms.pop(room_code, None)
            break

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port, debug=False)