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
    async_mode="gevent",
    ping_timeout=60,
    ping_interval=25,
)

rooms = {}

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0f172a">
<title>Tic Tac Toe</title>
<script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --pink:    #f472b6;
  --blue:    #60a5fa;
  --green:   #34d399;
  --indigo:  #6366f1;
  --purple:  #8b5cf6;
  --amber:   #fbbf24;
  --red:     #f87171;
  --surface: #1e293b;
  --surface2:#253347;
  --surface3:#1a2540;
  --bg:      #0f172a;
  --border:  #334155;
  --muted:   #64748b;
  --cell-size: min(28vw, 110px);
  --cell-font: min(11vw, 44px);
  --safe-b: env(safe-area-inset-bottom, 0px);
  --safe-t: env(safe-area-inset-top, 0px);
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
  padding: calc(var(--safe-t) + 12px) 16px calc(var(--safe-b) + 16px);
  overflow-x: hidden;
}

/* ── ANIMATED BACKGROUND ── */
body::before {
  content: '';
  position: fixed; inset: 0;
  background:
    radial-gradient(ellipse at 20% 50%, rgba(99,102,241,.18) 0%, transparent 55%),
    radial-gradient(ellipse at 80% 20%, rgba(236,72,153,.18) 0%, transparent 55%),
    radial-gradient(ellipse at 50% 90%, rgba(52,211,153,.08) 0%, transparent 50%);
  pointer-events: none; z-index: 0;
  animation: bgShift 12s ease-in-out infinite alternate;
}

/* Aurora sweep layer */
body::after {
  content: '';
  position: fixed; inset: 0;
  background: linear-gradient(
    105deg,
    transparent 40%,
    rgba(99,102,241,.06) 50%,
    rgba(236,72,153,.06) 55%,
    transparent 65%
  );
  background-size: 300% 300%;
  pointer-events: none; z-index: 0;
  animation: auroraSweep 8s ease-in-out infinite;
}

@keyframes auroraSweep {
  0%,100% { background-position: 0% 50%; opacity: .5; }
  50%      { background-position: 100% 50%; opacity: 1; }
}

/* Floating particles */
.particle {
  position: fixed;
  border-radius: 50%;
  pointer-events: none;
  z-index: 0;
  opacity: 0;
  animation: floatUp var(--dur, 8s) var(--delay, 0s) ease-in infinite;
}

@keyframes bgShift {
  0%   { opacity: .7; transform: scale(1); }
  50%  { opacity: 1; }
  100% { opacity: .8; transform: scale(1.05); }
}

@keyframes floatUp {
  0%   { opacity: 0; transform: translateY(0) scale(0); }
  10%  { opacity: .6; }
  90%  { opacity: .3; }
  100% { opacity: 0; transform: translateY(-100vh) scale(1.5) rotate(180deg); }
}

.container { position: relative; z-index: 1; width: 100%; max-width: 480px; }

/* ── HEADER ── */
h1 {
  font-size: clamp(1.7rem, 7vw, 2.4rem);
  font-weight: 900;
  background: linear-gradient(135deg, #818cf8, #ec4899, #f472b6);
  background-size: 200% 200%;
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  margin-bottom: 4px;
  animation: fadeDown .7s ease both, gradientShift 4s ease infinite;
  letter-spacing: -1px;
}

@keyframes gradientShift {
  0%, 100% { background-position: 0% 50%; }
  50%       { background-position: 100% 50%; }
}

.subtitle {
  color: var(--muted); font-size: clamp(.75rem, 3vw, .9rem);
  margin-bottom: 22px; animation: fadeDown .7s .12s ease both;
}

/* ── MODE SELECT ── */
#modeSelect { animation: fadeUp .5s ease both; }

.mode-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.mode-card {
  background: var(--surface);
  border: 2px solid var(--border);
  border-radius: 20px;
  padding: clamp(16px, 4vw, 24px) 12px;
  cursor: pointer;
  transition: border-color .2s, background .2s, transform .2s, box-shadow .2s;
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
  display: flex; flex-direction: column;
  align-items: center; gap: 8px;
  animation: cardEntrance .5s ease both;
}

.mode-card:nth-child(1) { animation-delay: .1s; }
.mode-card:nth-child(2) { animation-delay: .2s; }
.mode-card:nth-child(3) { animation-delay: .3s; }

@keyframes cardEntrance {
  from { opacity: 0; transform: translateY(20px) scale(.95); }
  to   { opacity: 1; transform: none; }
}

.mode-card:active { transform: scale(.93); }

@media (hover: hover) {
  .mode-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 30px rgba(0,0,0,.4);
  }
  .mode-card.cpu:hover   { border-color: var(--green);  background: rgba(52,211,153,.08); }
  .mode-card.local:hover { border-color: var(--amber);  background: rgba(251,191,36,.08); }
  .mode-card.online:hover{ border-color: var(--indigo); background: rgba(99,102,241,.08); }
}

.mode-card .icon {
  font-size: clamp(2rem, 8vw, 2.6rem);
  animation: iconBob 3s ease-in-out infinite;
  display: block;
}
.mode-card:nth-child(2) .icon { animation-delay: .5s; }
.mode-card:nth-child(3) .icon { animation-delay: 1s; }

@keyframes iconBob {
  0%, 100% { transform: translateY(0); }
  50%       { transform: translateY(-4px); }
}

.mode-card .mode-title { font-weight: 800; font-size: clamp(.82rem, 3vw, .98rem); }
.mode-card .mode-desc  { color: var(--muted); font-size: clamp(.62rem, 2.2vw, .74rem); line-height: 1.35; }

.mode-card.cpu   { border-color: rgba(52,211,153,.35); }
.mode-card.local { border-color: rgba(251,191,36,.35); }
.mode-card.online{ border-color: rgba(99,102,241,.35); }

/* ── PANEL BASE ── */
.panel {
  display: none;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 22px;
  padding: clamp(20px, 5vw, 30px);
  animation: panelSlideIn .35s cubic-bezier(.22,.68,0,1.2) both;
}

@keyframes panelSlideIn {
  from { opacity: 0; transform: translateY(24px) scale(.97); }
  to   { opacity: 1; transform: none; }
}

.panel h2 {
  color: #94a3b8; margin-bottom: 18px;
  font-size: .85rem; letter-spacing: 1.5px; text-transform: uppercase;
}

/* ── DIFFICULTY ── */
.diff-grid { display: grid; grid-template-columns: repeat(3,1fr); gap: 10px; }

.diff-btn {
  background: var(--bg);
  border: 2px solid var(--border);
  border-radius: 16px;
  padding: 16px 8px;
  color: white;
  font-weight: 700;
  font-size: clamp(.82rem, 3vw, .95rem);
  cursor: pointer;
  transition: all .2s;
  touch-action: manipulation;
  min-height: 72px;
  display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 4px;
  line-height: 1.3;
}

.diff-btn .diff-icon { font-size: 1.5rem; display: block; }
.diff-btn.easy   { border-color: rgba(52,211,153,.45);  color: var(--green); }
.diff-btn.medium { border-color: rgba(251,191,36,.45);  color: var(--amber); }
.diff-btn.hard   { border-color: rgba(244,114,182,.45); color: var(--pink); }

.diff-btn:active { transform: scale(.93); }
@media (hover:hover) {
  .diff-btn.easy:hover   { background: rgba(52,211,153,.1); transform: translateY(-2px); }
  .diff-btn.medium:hover { background: rgba(251,191,36,.1); transform: translateY(-2px); }
  .diff-btn.hard:hover   { background: rgba(244,114,182,.1); transform: translateY(-2px); }
}

/* ── ONLINE LOBBY ── */
.input-row { display: flex; gap: 8px; margin-bottom: 12px; }

input {
  flex: 1; padding: 14px 16px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 12px; color: white;
  font-size: 16px; outline: none;
  transition: border-color .2s, box-shadow .2s;
  text-transform: uppercase; letter-spacing: 3px;
  min-height: 52px; -webkit-appearance: none;
}

input:focus {
  border-color: var(--indigo);
  box-shadow: 0 0 0 3px rgba(99,102,241,.2);
}

input::placeholder { text-transform: none; letter-spacing: 0; color: #475569; }

button {
  padding: 14px 20px; border: none; border-radius: 12px;
  font-size: 1rem; font-weight: 700; cursor: pointer;
  transition: all .18s; position: relative; overflow: hidden;
  min-height: 52px; min-width: 52px;
  -webkit-appearance: none; touch-action: manipulation;
}

button::after {
  content: ''; position: absolute; inset: 0;
  background: rgba(255,255,255,.15);
  opacity: 0; transition: opacity .2s;
}
@media (hover:hover) { button:hover::after { opacity: 1; } }
button:active { transform: scale(.95); }

.btn-create {
  background: linear-gradient(135deg, var(--indigo), var(--purple));
  color: white; width: 100%; padding: 16px;
  margin-top: 4px; letter-spacing: .5px; border-radius: 14px;
  transition: all .2s, box-shadow .2s;
}
@media (hover:hover) {
  .btn-create:hover { box-shadow: 0 8px 24px rgba(99,102,241,.45); transform: translateY(-1px); }
}

.btn-join {
  background: linear-gradient(135deg, #0ea5e9, var(--indigo));
  color: white; white-space: nowrap;
}

.btn-back {
  background: transparent; border: 1px solid var(--border);
  color: var(--muted); width: 100%; margin-top: 12px;
  font-size: .9rem; min-height: 44px; border-radius: 12px;
}

.divider {
  display: flex; align-items: center; gap: 12px;
  margin: 16px 0; color: #475569; font-size: .85rem;
}
.divider::before, .divider::after { content: ''; flex: 1; height: 1px; background: var(--border); }

/* ── ROOM INFO BOX ── */
#roomInfo {
  background: rgba(99,102,241,.07);
  border: 1px dashed rgba(99,102,241,.6);
  border-radius: 16px; padding: 16px;
  margin-top: 14px; color: #a5b4fc;
  font-size: .85rem;
  animation: pulse-border 2.5s ease infinite;
}

.code-row {
  display: flex; align-items: center; justify-content: center;
  gap: 8px; margin-top: 8px; flex-wrap: wrap;
}

#roomInfo .code {
  font-size: clamp(1.4rem, 5.5vw, 1.8rem);
  font-weight: 900; letter-spacing: 6px; color: #818cf8;
  animation: codeGlow 2s ease-in-out infinite alternate;
}

@keyframes codeGlow {
  from { text-shadow: 0 0 8px rgba(129,140,248,.4); }
  to   { text-shadow: 0 0 20px rgba(129,140,248,.9), 0 0 40px rgba(129,140,248,.4); }
}

.btn-copy, .btn-share-btn {
  background: rgba(99,102,241,.2);
  color: #818cf8; border: 1px solid rgba(99,102,241,.4);
  border-radius: 10px; padding: 8px 16px;
  font-size: .82rem; min-height: 38px; font-weight: 700;
  cursor: pointer; touch-action: manipulation;
  transition: all .2s;
}
@media (hover:hover) {
  .btn-copy:hover, .btn-share-btn:hover { background: rgba(99,102,241,.35); transform: scale(1.05); }
}
.btn-share-btn { display: none; }

/* joinLinkWrap and joinLink styled inline in HTML */

/* ── HOW TO JOIN GUIDE ── */
.how-to-join {
  background: var(--surface3);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 16px;
  margin-top: 16px;
  text-align: left;
}

.how-to-join h3 {
  color: #94a3b8;
  font-size: .78rem;
  letter-spacing: 1.5px;
  text-transform: uppercase;
  margin-bottom: 14px;
  text-align: center;
}

.step-list { display: flex; flex-direction: column; gap: 10px; }

.step {
  display: flex; align-items: flex-start; gap: 12px;
  animation: stepIn .4s ease both;
}

.step:nth-child(1) { animation-delay: .05s; }
.step:nth-child(2) { animation-delay: .10s; }
.step:nth-child(3) { animation-delay: .15s; }
.step:nth-child(4) { animation-delay: .20s; }

@keyframes stepIn {
  from { opacity: 0; transform: translateX(-12px); }
  to   { opacity: 1; transform: none; }
}

.step-num {
  width: 26px; height: 26px;
  background: linear-gradient(135deg, var(--indigo), var(--purple));
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: .75rem; font-weight: 800;
  flex-shrink: 0; margin-top: 1px;
  box-shadow: 0 3px 10px rgba(99,102,241,.4);
}

.step-text {
  font-size: clamp(.78rem, 3vw, .87rem);
  color: #cbd5e1; line-height: 1.5;
}

.step-text strong { color: white; }
.step-text .tag {
  display: inline-block;
  background: rgba(99,102,241,.25);
  color: #818cf8; border-radius: 6px;
  padding: 1px 7px; font-size: .75rem; font-weight: 700;
  border: 1px solid rgba(99,102,241,.35);
}

.tab-btns {
  display: flex; gap: 6px; margin-bottom: 14px;
}

.tab-btn {
  flex: 1; padding: 8px;
  background: var(--bg); border: 1px solid var(--border);
  border-radius: 10px; color: var(--muted);
  font-size: .82rem; font-weight: 600;
  cursor: pointer; transition: all .2s;
  min-height: 38px; touch-action: manipulation;
}

.tab-btn.active {
  background: rgba(99,102,241,.2);
  border-color: var(--indigo); color: #818cf8;
}

.tab-content { display: none; }
.tab-content.active { display: block; }

/* ── IN-GAME ROOM BAR ── */
#gameRoomBar {
  margin-bottom: 10px;
  animation: fadeDown .4s ease both;
}

.game-room-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: rgba(99,102,241,.1);
  border: 1px solid rgba(99,102,241,.35);
  border-radius: 14px;
  padding: 8px 14px;
  gap: 10px;
}

.grb-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.grb-label {
  font-size: .72rem;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 1px;
  font-weight: 700;
  white-space: nowrap;
}

.grb-code {
  font-size: clamp(1rem, 4vw, 1.25rem);
  font-weight: 900;
  letter-spacing: 4px;
  color: #818cf8;
  animation: codeGlow 2s ease-in-out infinite alternate;
}

.grb-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.grb-btn {
  background: rgba(99,102,241,.2);
  color: #818cf8;
  border: 1px solid rgba(99,102,241,.4);
  border-radius: 10px;
  padding: 6px 12px;
  font-size: .78rem;
  font-weight: 700;
  min-height: 34px;
  cursor: pointer;
  touch-action: manipulation;
  transition: all .2s;
  white-space: nowrap;
}

@media (hover:hover) {
  .grb-btn:hover { background: rgba(99,102,241,.35); transform: scale(1.05); }
}

.grb-btn:active { transform: scale(.95); }

/* ── GAME AREA ── */
#game { display: none; animation: fadeUp .5s ease both; }

.game-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px; gap: 8px;
}

.mode-badge {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 50px; padding: 6px 14px;
  font-size: clamp(.7rem, 2.5vw, .8rem); color: var(--muted); font-weight: 600;
}

.player-badge {
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 50px; padding: 6px 16px;
  font-size: clamp(.8rem, 3vw, .95rem); font-weight: 700;
  transition: all .3s;
}

.btn-home {
  background: var(--surface); border: 1px solid var(--border);
  color: var(--muted); border-radius: 50px;
  padding: 6px 14px; font-size: .8rem; min-height: 36px; font-weight: 600;
}

.symbol-x { color: var(--pink); }
.symbol-o { color: var(--blue); }

/* ── SCOREBOARD ── */
.scoreboard {
  display: flex; align-items: center; justify-content: center;
  gap: 8px; margin-bottom: 12px;
}

.score-box {
  background: var(--surface); border: 2px solid var(--border);
  border-radius: 16px; padding: 10px 18px;
  min-width: clamp(70px, 20vw, 92px);
  transition: border-color .3s, box-shadow .3s, transform .3s;
}

.score-box .slabel { font-size: clamp(.6rem, 2vw, .7rem); color: var(--muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 2px; }
.score-box .sval   { font-size: clamp(1.4rem, 5.5vw, 1.8rem); font-weight: 900; transition: all .3s; }
.score-box.x-box .sval { color: var(--pink); }
.score-box.o-box .sval { color: var(--blue); }
.score-box.score-bump .sval { animation: scoreBump .45s cubic-bezier(.36,.07,.19,.97); }

.score-vs { color: var(--muted); font-size: .82rem; font-weight: 800; }

/* board styles moved to animations block above */

.cell {
  width: var(--cell-size); height: var(--cell-size);
  background: var(--surface); border: 2px solid var(--border);
  font-size: var(--cell-font);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; border-radius: clamp(10px, 3vw, 16px);
  transition: border-color .18s, transform .15s, background .18s, box-shadow .18s;
  user-select: none; touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
  position: relative; overflow: hidden;
}

/* ripple on click */
.cell::before {
  content: '';
  position: absolute;
  width: 100%; height: 100%;
  background: radial-gradient(circle, rgba(255,255,255,.25) 0%, transparent 70%);
  transform: scale(0);
  opacity: 0;
  transition: transform .3s, opacity .3s;
  border-radius: inherit;
}

.cell.ripple::before { transform: scale(2); opacity: 1; }
.cell.ripple-end::before { opacity: 0; }

@media (hover:hover) {
  .cell:hover:not(.taken):not(.blocked) {
    background: var(--surface2);
    border-color: var(--indigo);
    transform: scale(1.06);
    box-shadow: 0 6px 20px rgba(99,102,241,.3);
  }
}

.cell:active:not(.taken) { transform: scale(.92); }
.cell.taken   { cursor: default; }
.cell.blocked { cursor: not-allowed; }

/* cell.x, cell.o, cell.win, cellPop, winPulse moved to animations block */

/* statusBar, scoreBump, trophyBounce, overlayPop defined in animations block */

/* ── WIN OVERLAY ── */
#overlay {
  display: none; position: fixed; inset: 0;
  background: rgba(0,0,0,.8); z-index: 100;
  align-items: center; justify-content: center;
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  animation: fadeIn .3s ease; padding: 20px;
}
#overlay.show { display: flex; }

.overlay-box {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 26px;
  padding: clamp(28px,7vw,46px) clamp(24px,8vw,52px);
  text-align: center;
  animation: overlayPop .45s cubic-bezier(.22,.68,0,1.2) both;
  width: 100%; max-width: 360px;
  position: relative; overflow: hidden;
}

/* shimmer stripe on overlay */
.overlay-box::before {
  content: '';
  position: absolute; top: -50%; left: -50%;
  width: 200%; height: 200%;
  background: conic-gradient(from 0deg, transparent 0deg, rgba(255,255,255,.04) 60deg, transparent 120deg);
  animation: overlayRotate 6s linear infinite;
  pointer-events: none;
}

@keyframes overlayRotate { to { transform: rotate(360deg); } }

@keyframes overlayPop {
  0%   { transform: scale(.6) translateY(60px); opacity: 0; }
  65%  { transform: scale(1.04); }
  100% { transform: scale(1); opacity: 1; }
}

.overlay-box .trophy {
  font-size: clamp(3rem,13vw,4.5rem);
  margin-bottom: 12px;
  animation: trophyBounce .8s cubic-bezier(.36,.07,.19,.97) both .2s;
  display: block;
}

@keyframes trophyBounce {
  0%   { transform: scale(0) rotate(-30deg); opacity: 0; }
  60%  { transform: scale(1.3) rotate(10deg); }
  80%  { transform: scale(.92) rotate(-5deg); }
  100% { transform: scale(1) rotate(0deg); opacity: 1; }
}

.overlay-box h2 { font-size: clamp(1.5rem,6.5vw,2rem); margin-bottom: 8px; font-weight: 900; }
.overlay-box p  { color: #94a3b8; margin-bottom: 24px; font-size: clamp(.85rem,3.5vw,1rem); }

.overlay-btns { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; position: relative; }

.btn-play-again {
  background: linear-gradient(135deg, var(--indigo), #ec4899);
  color: white; padding: 14px 28px; border-radius: 50px; font-size: 1rem;
  box-shadow: 0 6px 20px rgba(99,102,241,.4);
}
@media (hover:hover) { .btn-play-again:hover { box-shadow: 0 10px 30px rgba(99,102,241,.6); transform: translateY(-2px); } }

.btn-home-overlay {
  background: var(--surface2); border: 1px solid var(--border);
  color: var(--muted); padding: 14px 20px; border-radius: 50px; font-size: .9rem;
}

/* ── CONFETTI PARTICLES ── */
.confetti {
  position: fixed;
  width: 8px; height: 8px;
  border-radius: 2px;
  pointer-events: none;
  z-index: 110;
  animation: confettiFall var(--dur) var(--delay) ease-in forwards;
}

@keyframes confettiFall {
  0%   { transform: translateY(-10px) rotate(0deg); opacity: 1; }
  100% { transform: translateY(100vh) rotate(720deg); opacity: 0; }
}

/* ── CPU THINKING DOTS ── */
.thinking-dots { display: inline-flex; gap: 4px; align-items: center; }
.thinking-dots span {
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--amber);
  animation: dotBounce .9s ease infinite;
}
.thinking-dots span:nth-child(2) { animation-delay: .15s; }
.thinking-dots span:nth-child(3) { animation-delay: .3s; }

@keyframes dotBounce {
  0%,80%,100% { transform: scale(1) translateY(0); opacity: .6; }
  40%          { transform: scale(1.3) translateY(-4px); opacity: 1; }
}

/* ── TOAST ── */
#toast {
  position: fixed;
  bottom: calc(var(--safe-b) + 24px);
  left: 50%; transform: translateX(-50%) translateY(120px);
  background: #ef4444; color: white;
  padding: 12px 24px; border-radius: 50px;
  font-weight: 700; font-size: .9rem;
  transition: transform .4s cubic-bezier(.36,.07,.19,.97);
  z-index: 200; white-space: nowrap;
  max-width: calc(100vw - 40px); text-align: center;
  box-shadow: 0 6px 20px rgba(0,0,0,.35);
}
#toast.show { transform: translateX(-50%) translateY(0); }

/* ── WAITING FOR OPPONENT SCREEN ── */
.waiting-screen {
  display: flex; flex-direction: column;
  align-items: center; gap: 12px; padding: 10px 0;
}

.waiting-anim {
  width: 60px; height: 60px; position: relative;
  margin: 8px auto;
}

.waiting-anim .ring {
  position: absolute; inset: 0;
  border-radius: 50%;
  border: 3px solid transparent;
  border-top-color: var(--indigo);
  animation: spin var(--s, 1.2s) linear infinite;
}

.waiting-anim .ring:nth-child(2) { inset: 8px; border-top-color: var(--purple); --s: 1.8s; animation-direction: reverse; }
.waiting-anim .ring:nth-child(3) { inset: 16px; border-top-color: var(--pink); --s: 2.4s; }

@keyframes spin { to { transform: rotate(360deg); } }

/* ── ANIMATIONS ── */
@keyframes fadeDown { from { opacity:0; transform:translateY(-18px); } to { opacity:1; transform:none; } }
@keyframes fadeUp   { from { opacity:0; transform:translateY(18px);  } to { opacity:1; transform:none; } }
@keyframes fadeIn   { from { opacity:0; } to { opacity:1; } }

@keyframes pulse-border {
  0%,100% { border-color: rgba(99,102,241,.6); }
  50%      { border-color: rgba(167,139,250,.9); box-shadow: 0 0 16px rgba(99,102,241,.2); }
}

/* ── NEW: Board entrance with perspective tilt ── */
@keyframes boardTilt {
  0%   { opacity:0; transform: perspective(600px) rotateX(25deg) scale(.85); }
  60%  { transform: perspective(600px) rotateX(-4deg) scale(1.02); }
  100% { opacity:1; transform: perspective(600px) rotateX(0deg) scale(1); }
}

/* ── NEW: Cell shimmer sweep on hover ── */
.cell::after {
  content: '';
  position: absolute;
  top: -100%; left: -60%;
  width: 40%; height: 300%;
  background: linear-gradient(105deg, transparent, rgba(255,255,255,.18), transparent);
  transform: skewX(-15deg);
  opacity: 0;
  transition: none;
  pointer-events: none;
}
@media (hover:hover) {
  .cell:hover:not(.taken):not(.blocked)::after {
    animation: shimmerSweep .5s ease forwards;
  }
}

@keyframes shimmerSweep {
  0%   { opacity: 1; left: -60%; }
  100% { opacity: 0; left: 140%; }
}

/* ── NEW: X draw-in with stroke animation ── */
.cell.x {
  color: var(--pink); border-color: var(--pink);
  animation: cellPopX .42s cubic-bezier(.36,.07,.19,.97) both;
  box-shadow: 0 4px 14px rgba(244,114,182,.3);
}

.cell.o {
  color: var(--blue); border-color: var(--blue);
  animation: cellPopO .42s cubic-bezier(.36,.07,.19,.97) both;
  box-shadow: 0 4px 14px rgba(96,165,250,.3);
}

@keyframes cellPopX {
  0%   { transform: scale(0) rotate(-30deg); opacity: 0; filter: blur(4px); }
  50%  { transform: scale(1.3) rotate(8deg);  filter: blur(0); }
  75%  { transform: scale(.88) rotate(-3deg); }
  100% { transform: scale(1)   rotate(0deg);  opacity: 1; }
}

@keyframes cellPopO {
  0%   { transform: scale(0); opacity: 0; filter: blur(6px); }
  55%  { transform: scale(1.28); }
  80%  { transform: scale(.9); }
  100% { transform: scale(1); opacity: 1; filter: blur(0); }
}

/* ── NEW: Win shockwave ── */
.cell.win {
  animation: winPulse .55s ease infinite alternate;
  z-index: 2;
}
.cell.x.win {
  background: rgba(244,114,182,.2);
  box-shadow: 0 0 24px rgba(244,114,182,.6), 0 0 48px rgba(244,114,182,.2);
}
.cell.o.win {
  background: rgba(96,165,250,.2);
  box-shadow: 0 0 24px rgba(96,165,250,.6), 0 0 48px rgba(96,165,250,.2);
}

@keyframes winPulse {
  from { transform: scale(1); }
  to   { transform: scale(1.1) rotate(1deg); }
}

/* Shockwave ring that expands from win cells */
.shockwave {
  position: fixed;
  border-radius: 50%;
  pointer-events: none;
  z-index: 50;
  animation: shockwaveExpand .7s ease-out forwards;
}

@keyframes shockwaveExpand {
  0%   { width: 20px; height: 20px; margin: -10px; opacity: .9; border-width: 4px; }
  100% { width: 200px; height: 200px; margin: -100px; opacity: 0; border-width: 1px; }
}

/* ── NEW: Turn-switch flash on whole board ── */
@keyframes boardFlash {
  0%,100% { filter: brightness(1); }
  50%      { filter: brightness(1.35) saturate(1.4); }
}

/* ── NEW: Neon grid lines that pulse ── */
#board {
  display: grid;
  grid-template-columns: repeat(3, var(--cell-size));
  gap: clamp(8px, 2.5vw, 12px);
  justify-content: center;
  margin: 0 auto 14px;
  animation: boardTilt .65s cubic-bezier(.22,.68,0,1.1) both;
  position: relative;
}

/* Grid neon cross-lines overlay */
#board::before, #board::after {
  content: '';
  position: absolute;
  background: linear-gradient(90deg, transparent, rgba(99,102,241,.25), transparent);
  pointer-events: none;
  border-radius: 2px;
  animation: gridLinePulse 3s ease-in-out infinite;
}

#board::before {
  width: 100%; height: 2px;
  top: calc(var(--cell-size) + clamp(8px,2.5vw,12px) / 2);
  left: 0;
}

#board::after {
  width: 2px; height: 100%;
  left: calc(var(--cell-size) + clamp(8px,2.5vw,12px) / 2);
  top: 0;
  background: linear-gradient(180deg, transparent, rgba(99,102,241,.25), transparent);
}

@keyframes gridLinePulse {
  0%,100% { opacity: .4; }
  50%      { opacity: 1; box-shadow: 0 0 8px rgba(99,102,241,.5); }
}

/* ── NEW: Mode card sparkle on hover ── */
.mode-card { position: relative; overflow: hidden; }
.mode-card::after {
  content: '✦';
  position: absolute;
  font-size: .7rem;
  color: rgba(255,255,255,.0);
  top: 8px; right: 10px;
  transition: all .3s;
}
@media (hover:hover) {
  .mode-card:hover::after {
    color: rgba(255,255,255,.5);
    animation: sparkleSpin 1s ease infinite;
  }
}

@keyframes sparkleSpin {
  0%   { transform: rotate(0deg) scale(1); }
  50%  { transform: rotate(180deg) scale(1.4); }
  100% { transform: rotate(360deg) scale(1); }
}

/* ── NEW: Score box pulse on active turn ── */
.score-box.active-x {
  border-color: var(--pink);
  box-shadow: 0 0 16px rgba(244,114,182,.25);
  transform: scale(1.04);
  animation: scoreActivePulse 1.2s ease-in-out infinite;
}
.score-box.active-o {
  border-color: var(--blue);
  box-shadow: 0 0 16px rgba(96,165,250,.25);
  transform: scale(1.04);
  animation: scoreActivePulseBlue 1.2s ease-in-out infinite;
}

@keyframes scoreActivePulse {
  0%,100% { box-shadow: 0 0 10px rgba(244,114,182,.25); }
  50%      { box-shadow: 0 0 25px rgba(244,114,182,.55); }
}

@keyframes scoreActivePulseBlue {
  0%,100% { box-shadow: 0 0 10px rgba(96,165,250,.25); }
  50%      { box-shadow: 0 0 25px rgba(96,165,250,.55); }
}

/* ── NEW: Player badge glow when it's your turn ── */
.player-badge.my-turn {
  border-color: var(--indigo);
  background: rgba(99,102,241,.18);
  animation: badgeGlow 1.5s ease-in-out infinite;
}

@keyframes badgeGlow {
  0%,100% { box-shadow: 0 0 0 0 rgba(99,102,241,.4); }
  50%      { box-shadow: 0 0 0 6px rgba(99,102,241,0); }
}

/* ── NEW: Status bar slide-replace animation ── */
#statusBar {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 50px; padding: 10px 24px;
  display: inline-block;
  font-size: clamp(.85rem, 3.5vw, 1rem); font-weight: 700;
  min-width: clamp(160px, 60vw, 220px);
  transition: all .3s;
}

#statusBar.your-turn {
  border-color: var(--indigo);
  background: rgba(99,102,241,.18);
  animation: statusPulse 1.5s ease infinite;
  color: #a5b4fc;
}

#statusBar.waiting { animation: waitingPulse 1.5s ease infinite; color: var(--muted); }
#statusBar.thinking { color: var(--amber); border-color: rgba(251,191,36,.5); background: rgba(251,191,36,.08); }

@keyframes statusPulse {
  0%,100% { box-shadow: 0 0 0 0 rgba(99,102,241,.5); }
  50%      { box-shadow: 0 0 0 10px rgba(99,102,241,0); }
}
@keyframes waitingPulse { 0%,100% { opacity:1; } 50% { opacity:.4; } }

/* ── NEW: Button ripple press ── */
.btn-create, .btn-join, .diff-btn {
  transition: all .18s, box-shadow .2s;
}
.btn-create:active  { transform: scale(.95); box-shadow: 0 0 0 4px rgba(99,102,241,.3) !important; }
.btn-join:active    { transform: scale(.95); box-shadow: 0 0 0 4px rgba(14,165,233,.3) !important; }
.diff-btn:active    { transform: scale(.93); }

/* ── NEW: Overlay title shimmer ── */
.overlay-box h2 {
  font-size: clamp(1.5rem,6.5vw,2rem);
  margin-bottom: 8px; font-weight: 900;
  background: linear-gradient(90deg, white 20%, #818cf8 50%, #ec4899 65%, white 80%);
  background-size: 200% auto;
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  animation: textShimmer 2.5s linear infinite .3s;
}

@keyframes textShimmer {
  0%   { background-position: 200% center; }
  100% { background-position: -200% center; }
}

/* ── NEW: Confetti physics variation ── */
@keyframes confettiFall {
  0%   { transform: translateY(-10px) rotate(0deg) translateX(0); opacity: 1; }
  25%  { transform: translateY(25vh) rotate(180deg) translateX(var(--sway, 20px)); }
  75%  { transform: translateY(75vh) rotate(540deg) translateX(calc(var(--sway, 20px) * -1)); }
  100% { transform: translateY(105vh) rotate(720deg) translateX(0); opacity: 0; }
}

/* ── NEW: Room code glow ── */
@keyframes codeGlow {
  from { text-shadow: 0 0 8px rgba(129,140,248,.4); }
  to   { text-shadow: 0 0 24px rgba(129,140,248,1), 0 0 48px rgba(129,140,248,.4), 0 0 2px white; }
}

/* ── NEW: Score bump with color flash ── */
@keyframes scoreBump {
  0%   { transform: scale(1); }
  30%  { transform: scale(1.7); filter: brightness(1.5); }
  60%  { transform: scale(.88); }
  100% { transform: scale(1); filter: brightness(1); }
}

/* ── NEW: Trophy spin on win ── */
@keyframes trophyBounce {
  0%   { transform: scale(0) rotate(-30deg); opacity: 0; }
  40%  { transform: scale(1.4) rotate(15deg); }
  65%  { transform: scale(.85) rotate(-8deg); }
  80%  { transform: scale(1.1) rotate(4deg); }
  100% { transform: scale(1) rotate(0deg); opacity: 1; }
}

/* ── NEW: Header letter-by-letter entrance ── */
h1 span.letter {
  display: inline-block;
  animation: letterDrop .5s cubic-bezier(.36,.07,.19,.97) both;
}

@keyframes letterDrop {
  from { opacity:0; transform: translateY(-20px) rotate(-8deg); }
  to   { opacity:1; transform: none; }
}

/* ── RESPONSIVE ── */
@media (max-height: 650px) {
  h1 { font-size: 1.35rem; margin-bottom: 2px; }
  .subtitle { margin-bottom: 12px; font-size: .75rem; }
  .mode-card { padding: 12px 8px; }
  .scoreboard { margin-bottom: 8px; }
  #board { gap: 8px; margin-bottom: 10px; }
  .game-header { margin-bottom: 8px; }
}

@media (max-width: 360px) {
  :root { --cell-size: 26vw; --cell-font: 10vw; }
  .mode-grid { gap: 8px; }
}
</style>
</head>
<body>

<!-- Floating particles injected by JS -->

<div class="container">
  <h1>⚔️ Tic Tac Toe</h1>
  <p class="subtitle">3 ways to play · Offline &amp; Online</p>

  <!-- ═══ MODE SELECT ═══ -->
  <div id="modeSelect">
    <div class="mode-grid">
      <div class="mode-card cpu" onclick="showDiff()">
        <span class="icon">🤖</span>
        <div class="mode-title">vs Computer</div>
        <div class="mode-desc">Solo AI battle</div>
      </div>
      <div class="mode-card local" onclick="startLocal()">
        <span class="icon">👥</span>
        <div class="mode-title">Local 2P</div>
        <div class="mode-desc">Pass &amp; play</div>
      </div>
      <div class="mode-card online" onclick="showOnline()">
        <span class="icon">🌐</span>
        <div class="mode-title">Online</div>
        <div class="mode-desc">Play with friend</div>
      </div>
    </div>
  </div>

  <!-- ═══ DIFFICULTY ═══ -->
  <div id="diffPanel" class="panel">
    <h2>🤖 Choose Difficulty</h2>
    <div class="diff-grid">
      <button class="diff-btn easy"   onclick="startCPU('easy')">
        <span class="diff-icon">😊</span>Easy
      </button>
      <button class="diff-btn medium" onclick="startCPU('medium')">
        <span class="diff-icon">🤔</span>Medium
      </button>
      <button class="diff-btn hard"   onclick="startCPU('hard')">
        <span class="diff-icon">💀</span>Hard
      </button>
    </div>
    <button class="btn-back" onclick="backToMenu()">← Back to Menu</button>
  </div>

  <!-- ═══ ONLINE LOBBY ═══ -->
  <div id="onlineLobby" class="panel">
    <h2>🌐 Online Multiplayer</h2>

    <!-- tab switch: Host / Join -->
    <div class="tab-btns">
      <button class="tab-btn active" id="tabHost" onclick="switchTab('host')">🏠 Host a Room</button>
      <button class="tab-btn"        id="tabJoin" onclick="switchTab('join')">🔗 Join a Room</button>
    </div>

    <!-- HOST TAB -->
    <div class="tab-content active" id="hostTab">
      <button class="btn-create" onclick="createRoom()">✨ Create New Room</button>

      <div id="roomInfo" style="display:none;">
        <div style="font-size:.82rem; color:#94a3b8; margin-bottom:4px;">📋 Share this with your friend:</div>
        <div class="code-row">
          <span class="code" id="roomCode"></span>
          <button class="btn-copy" onclick="copyLink()">🔗 Copy Link</button>
          <button class="btn-share-btn" id="btnShare" onclick="shareLink()">📤 Share</button>
        </div>
        <div id="joinLinkWrap" style="display:none; margin-top:10px; word-break:break-all;">
          <a id="joinLink" href="#" target="_blank" style="color:#818cf8; font-size:.72rem; text-decoration:underline; opacity:.8;"></a>
        </div>
      </div>

      <div id="howToJoin" style="display:none;"></div>

      <!-- Waiting for opponent indicator -->
      <div id="waitingMsg" style="display:none; align-items:center; justify-content:center; gap:12px; padding:16px 0; color:var(--muted); font-size:.9rem; font-weight:600;">
        <div class="waiting-anim" style="width:32px;height:32px;">
          <div class="ring"></div><div class="ring"></div><div class="ring"></div>
        </div>
        Waiting for your friend to join…
      </div>
    </div><!-- end hostTab -->

    <!-- JOIN TAB -->
    <div class="tab-content" id="joinTab">
      <div class="input-row">
        <input id="roomInput" placeholder="e.g. AB3X9Z" maxlength="6"
               autocomplete="off" autocorrect="off" spellcheck="false">
        <button class="btn-join" onclick="joinRoom()">Join →</button>
      </div>
    </div>

    <button class="btn-back" onclick="backToMenu()">← Back to Menu</button>
  </div>

  <!-- ═══ GAME BOARD ═══ -->
  <div id="game">
    <div class="game-header">
      <button class="btn-home" onclick="backToMenu()">🏠</button>
      <div class="player-badge" id="playerBadge">—</div>
      <div class="mode-badge"   id="modeBadge">—</div>
    </div>

    <!-- In-game room code + share bar (online only) -->
    <div id="gameRoomBar" style="display:none;">
      <div class="game-room-bar">
        <div class="grb-left">
          <span class="grb-label">Room</span>
          <span class="grb-code" id="gameRoomCode">——</span>
        </div>
        <div class="grb-actions">
          <button class="grb-btn" onclick="copyGameLink()" title="Copy invite link">🔗 Copy Link</button>
          <button class="grb-btn grb-share" id="grbShare" onclick="shareGameLink()" title="Share" style="display:none;">📤</button>
        </div>
      </div>
      <div id="gameRoomLink" style="display:none; text-align:center; padding: 4px 0 6px; font-size:.7rem;">
        <a id="gameRoomLinkA" href="#" target="_blank" style="color:#818cf8; text-decoration:underline; word-break:break-all; opacity:.8;"></a>
      </div>
    </div>

    <div class="scoreboard">
      <div class="score-box x-box" id="scoreX">
        <div class="slabel" id="labelX">Player X</div>
        <div class="sval"   id="scoreXVal">0</div>
      </div>
      <div class="score-vs">VS</div>
      <div class="score-box o-box" id="scoreO">
        <div class="slabel" id="labelO">Player O</div>
        <div class="sval"   id="scoreOVal">0</div>
      </div>
    </div>

    <div id="board"></div>
    <div id="statusBar">—</div>
  </div>
</div>

<!-- WIN OVERLAY -->
<div id="overlay">
  <div class="overlay-box">
    <span class="trophy" id="overlayIcon"></span>
    <h2 id="overlayTitle"></h2>
    <p  id="overlaySubtitle"></p>
    <div class="overlay-btns">
      <button class="btn-play-again"  onclick="playAgain()">▶ Play Again</button>
      <button class="btn-home-overlay" onclick="backToMenu()">🏠 Menu</button>
    </div>
  </div>
</div>

<!-- TOAST -->
<div id="toast"></div>

<script>
// ═══════════════════════════════════════════════════════
//  FLOATING BACKGROUND PARTICLES
// ═══════════════════════════════════════════════════════
(function spawnParticles() {
  const colors = ['rgba(99,102,241,.5)','rgba(236,72,153,.5)','rgba(52,211,153,.4)','rgba(96,165,250,.4)','rgba(251,191,36,.35)'];
  for (let i = 0; i < 18; i++) {
    const p = document.createElement('div');
    p.className = 'particle';
    const size = 4 + Math.random() * 8;
    p.style.cssText = `
      width:${size}px; height:${size}px;
      left:${Math.random()*100}%;
      bottom: -20px;
      background: ${colors[Math.floor(Math.random()*colors.length)]};
      --dur: ${6+Math.random()*10}s;
      --delay: ${Math.random()*8}s;
    `;
    document.body.appendChild(p);
  }
})();

// ═══════════════════════════════════════════════════════
//  STATE
// ═══════════════════════════════════════════════════════
let gameMode  = null;
let cpuDiff   = 'medium';
let localBoard = Array(9).fill('');
let localTurn  = 'X';
let mySymbol   = '';
let room       = '';
let gameActive = false;
let scores     = { X: 0, O: 0 };

const WIN_COMBOS = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];

// ═══════════════════════════════════════════════════════
//  AUTO-JOIN
// ═══════════════════════════════════════════════════════
const AUTO_JOIN_ROOM = "{{ auto_join_room }}";

// ═══════════════════════════════════════════════════════
//  SOCKET
// ═══════════════════════════════════════════════════════
const socket = io({ transports: ['websocket', 'polling'] });

if (AUTO_JOIN_ROOM) {
  showOnline();
  switchTab('join');
  document.getElementById('roomInput').value = AUTO_JOIN_ROOM;
  socket.on('connect', () => socket.emit('join', { room: AUTO_JOIN_ROOM }));
}

if (navigator.share) document.getElementById('btnShare').style.display = 'inline-flex';

// ═══════════════════════════════════════════════════════
//  BUILD BOARD
// ═══════════════════════════════════════════════════════
const boardDiv = document.getElementById('board');
for (let i = 0; i < 9; i++) {
  const cell = document.createElement('div');
  cell.className = 'cell';
  cell.dataset.index = i;
  cell.addEventListener('click',    () => handleCellClick(i));
  cell.addEventListener('touchend', (e) => { e.preventDefault(); handleCellClick(i); }, { passive: false });
  boardDiv.appendChild(cell);
}

// ═══════════════════════════════════════════════════════
//  UI HELPERS
// ═══════════════════════════════════════════════════════
function show(id)     { document.getElementById(id).style.display = 'block'; }
function hide(id)     { document.getElementById(id).style.display = 'none';  }

function setStatus(msg, cls) {
  const bar = document.getElementById('statusBar');
  if (typeof msg === 'string') bar.textContent = msg;
  const wasYourTurn = bar.className.includes('your-turn');
  bar.className = cls || '';
  bar.style.animation = 'none';
  bar.offsetHeight;
  bar.style.animation = '';
  // Flash board and glow badge on your-turn
  const isYourTurn = cls === 'your-turn';
  if (isYourTurn && !wasYourTurn && gameActive) flashBoard();
  setPlayerBadgeGlow(isYourTurn);
}

function setThinkingStatus() {
  const bar = document.getElementById('statusBar');
  bar.innerHTML = `🤖 Thinking <span class="thinking-dots"><span></span><span></span><span></span></span>`;
  bar.className = 'thinking';
}

function renderBoard(board) {
  document.querySelectorAll('.cell').forEach((c, i) => {
    const val = board[i];
    const display = val === 'X' ? '✗' : val === 'O' ? '○' : '';
    if (display && c.textContent !== display) {
      c.textContent = display;
      c.className = 'cell taken ' + val.toLowerCase();
    } else if (!val) {
      c.textContent = ''; c.className = 'cell';
    }
  });
}

function clearBoard() {
  document.querySelectorAll('.cell').forEach(c => { c.textContent = ''; c.className = 'cell'; });
}

function highlightWin(board, winner) {
  const cells = document.querySelectorAll('.cell');
  const color = winner === 'X' ? '#f472b6' : '#60a5fa';
  WIN_COMBOS.forEach(combo => {
    if (combo.every(i => board[i] === winner)) {
      combo.forEach((i, idx) => {
        cells[i].classList.add('win');
        // Staggered shockwaves
        setTimeout(() => triggerShockwave(i, color), idx * 120);
      });
    }
  });
}

function triggerRipple(pos) {
  const cells = document.querySelectorAll('.cell');
  const c = cells[pos];
  c.classList.add('ripple');
  setTimeout(() => { c.classList.remove('ripple'); c.classList.add('ripple-end'); }, 300);
  setTimeout(() => c.classList.remove('ripple-end'), 600);
}

// Shockwave ring that bursts from each win cell
function triggerShockwave(pos, color) {
  const cells = document.querySelectorAll('.cell');
  const c = cells[pos];
  const rect = c.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top  + rect.height / 2;
  const sw = document.createElement('div');
  sw.className = 'shockwave';
  sw.style.cssText = `
    left:${cx}px; top:${cy}px;
    border: 3px solid ${color};
    position: fixed;
  `;
  document.body.appendChild(sw);
  setTimeout(() => sw.remove(), 800);
}

// Flash the board on turn switch
function flashBoard() {
  const b = document.getElementById('board');
  b.style.animation = 'none';
  b.offsetHeight;
  b.style.animation = 'boardFlash .35s ease';
  setTimeout(() => b.style.animation = '', 400);
}

// Glow badge when it's your turn
function setPlayerBadgeGlow(isMyTurn) {
  const badge = document.getElementById('playerBadge');
  if (isMyTurn) badge.classList.add('my-turn');
  else badge.classList.remove('my-turn');
}

function updateScoreUI() {
  document.getElementById('scoreXVal').textContent = scores.X;
  document.getElementById('scoreOVal').textContent = scores.O;
}

function bumpScore(player) {
  scores[player]++;
  updateScoreUI();
  const box = document.getElementById(player === 'X' ? 'scoreX' : 'scoreO');
  box.classList.add('score-bump');
  setTimeout(() => box.classList.remove('score-bump'), 500);
}

function setActiveScore(turn) {
  document.getElementById('scoreX').className = 'score-box x-box' + (turn === 'X' ? ' active-x' : '');
  document.getElementById('scoreO').className = 'score-box o-box' + (turn === 'O' ? ' active-o' : '');
}

function showOverlay(icon, title, subtitle, isWin) {
  document.getElementById('overlayIcon').textContent    = icon;
  document.getElementById('overlayTitle').textContent   = title;
  document.getElementById('overlaySubtitle').textContent = subtitle;
  document.getElementById('overlay').classList.add('show');
  if (isWin) spawnConfetti();
}

function hideOverlay() { document.getElementById('overlay').classList.remove('show'); }

function showToast(msg, color = '#ef4444') {
  const t = document.getElementById('toast');
  t.textContent = msg; t.style.background = color;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 3000);
}

// ═══════════════════════════════════════════════════════
//  CONFETTI
// ═══════════════════════════════════════════════════════
function spawnConfetti() {
  const colors = ['#f472b6','#60a5fa','#34d399','#fbbf24','#a78bfa','#f87171'];
  for (let i = 0; i < 65; i++) {
    const c = document.createElement('div');
    c.className = 'confetti';
    const sway = (Math.random() - 0.5) * 120;
    c.style.cssText = `
      left: ${Math.random()*100}vw;
      background: ${colors[Math.floor(Math.random()*colors.length)]};
      width: ${5+Math.random()*9}px;
      height: ${5+Math.random()*9}px;
      border-radius: ${Math.random()>.5 ? '50%' : '2px'};
      --dur: ${1.6+Math.random()*2.8}s;
      --delay: ${Math.random()*.9}s;
      --sway: ${sway}px;
      top: 0;
    `;
    document.body.appendChild(c);
    setTimeout(() => c.remove(), 4500);
  }
}

// Animate h1 letters one by one
(function animateTitle() {
  const h1 = document.querySelector('h1');
  const text = h1.textContent;
  h1.innerHTML = [...text].map((ch, i) =>
    ch === ' ' ? ' ' : `<span class="letter" style="animation-delay:${i * 0.06}s">${ch}</span>`
  ).join('');
})();

// ═══════════════════════════════════════════════════════
//  NAVIGATION
// ═══════════════════════════════════════════════════════
function showSection(id) {
  ['modeSelect','diffPanel','onlineLobby','game'].forEach(s => {
    document.getElementById(s).style.display = 'none';
  });
  document.getElementById(id).style.display = 'block';
}

function backToMenu() {
  hideOverlay();
  gameMode = null; gameActive = false;
  scores = { X: 0, O: 0 }; mySymbol = ''; room = '';
  // Reset online lobby UI
  document.getElementById('roomInfo').style.display = 'none';
  document.getElementById('joinLinkWrap').style.display = 'none';
  document.getElementById('howToJoin').style.display = 'none';
  document.getElementById('waitingMsg').style.display = 'none';
  document.getElementById('roomCode').textContent = '';
  document.getElementById('inlineCode').textContent = '------';
  document.getElementById('roomInput').value = '';
  hideGameRoomBar();
  // Reset status bar inline styles
  const bar = document.getElementById('statusBar');
  bar.style.borderRadius=''; bar.style.minWidth=''; bar.style.padding='';
  bar.textContent = '—'; bar.className = '';
  showSection('modeSelect');
}

function showDiff()   { showSection('diffPanel'); }
function showOnline() { showSection('onlineLobby'); }

function switchTab(tab) {
  document.getElementById('tabHost').classList.toggle('active', tab === 'host');
  document.getElementById('tabJoin').classList.toggle('active', tab === 'join');
  document.getElementById('hostTab').classList.toggle('active', tab === 'host');
  document.getElementById('joinTab').classList.toggle('active', tab === 'join');
}

// ═══════════════════════════════════════════════════════
//  MODE: VS COMPUTER
// ═══════════════════════════════════════════════════════
function startCPU(diff) {
  cpuDiff = diff; gameMode = 'cpu'; mySymbol = 'X';
  localBoard = Array(9).fill(''); localTurn = 'X';
  gameActive = true; scores = { X: 0, O: 0 };

  const icons = { easy: '😊', medium: '🤔', hard: '💀' };
  document.getElementById('modeBadge').textContent = icons[diff] + ' ' + diff[0].toUpperCase() + diff.slice(1);
  document.getElementById('playerBadge').innerHTML = `You: <span class="symbol-x">✗ X</span>`;
  document.getElementById('labelX').textContent = 'You';
  document.getElementById('labelO').textContent  = '🤖 CPU';
  updateScoreUI(); clearBoard(); hideOverlay();
  showSection('game');
  setStatus('🎯 Your turn!', 'your-turn');
  setActiveScore('X');
}

// ═══════════════════════════════════════════════════════
//  MODE: LOCAL 2P
// ═══════════════════════════════════════════════════════
function startLocal() {
  gameMode = 'local'; mySymbol = 'X';
  localBoard = Array(9).fill(''); localTurn = 'X';
  gameActive = true; scores = { X: 0, O: 0 };

  document.getElementById('modeBadge').textContent = '👥 Local';
  document.getElementById('playerBadge').innerHTML = `Turn: <span class="symbol-x">✗ X</span>`;
  document.getElementById('labelX').textContent = 'Player X';
  document.getElementById('labelO').textContent  = 'Player O';
  updateScoreUI(); clearBoard(); hideOverlay();
  showSection('game');
  setStatus('✗ X goes first!', 'your-turn');
  setActiveScore('X');
}

// ═══════════════════════════════════════════════════════
//  CELL CLICK ROUTER
// ═══════════════════════════════════════════════════════
function handleCellClick(pos) {
  if (!gameActive) return;
  if (gameMode === 'cpu')    handleCPUMove(pos);
  else if (gameMode === 'local')  handleLocalMove(pos);
  else if (gameMode === 'online') handleOnlineMove(pos);
}

function placeLocal(pos, player) {
  if (localBoard[pos] !== '') return false;
  localBoard[pos] = player;
  renderBoard(localBoard);
  triggerRipple(pos);
  return true;
}

function checkLocalEnd(player, winLabel) {
  if (checkWinner(localBoard, player)) {
    highlightWin(localBoard, player);
    bumpScore(player);
    const iWon = (gameMode === 'cpu' && player === 'X') || gameMode === 'local';
    showOverlay(
      player === 'X' ? '🏆' : (gameMode === 'cpu' ? '🤖' : '🏆'),
      winLabel + ' Wins!',
      gameMode === 'cpu'
        ? (player === 'X' ? 'You crushed the computer!' : 'The CPU wins this time!')
        : `Player ${player} takes the round!`,
      iWon
    );
    gameActive = false; return true;
  }
  if (!localBoard.includes('')) {
    showOverlay('🤝', "It's a Draw!", 'A perfectly balanced game.', false);
    gameActive = false; return true;
  }
  return false;
}

// LOCAL 2P
function handleLocalMove(pos) {
  if (!placeLocal(pos, localTurn)) return;
  if (checkLocalEnd(localTurn, `Player ${localTurn}`)) return;
  localTurn = localTurn === 'X' ? 'O' : 'X';
  const sym = localTurn === 'X'
    ? '<span class="symbol-x">✗ X</span>'
    : '<span class="symbol-o">○ O</span>';
  document.getElementById('playerBadge').innerHTML = `Turn: ${sym}`;
  setStatus(localTurn === 'X' ? "✗ X's turn" : "○ O's turn", 'your-turn');
  setActiveScore(localTurn);
}

// VS CPU
function handleCPUMove(pos) {
  if (localTurn !== 'X') return;
  if (!placeLocal(pos, 'X')) return;
  if (checkLocalEnd('X', 'You')) return;
  localTurn = 'O';
  setThinkingStatus();
  setActiveScore('O');
  document.querySelectorAll('.cell').forEach(c => c.classList.add('blocked'));

  const delay = cpuDiff === 'easy' ? 350 : cpuDiff === 'medium' ? 600 : 750;
  setTimeout(() => {
    document.querySelectorAll('.cell').forEach(c => c.classList.remove('blocked'));
    const cpuPos = getCPUMove(localBoard, cpuDiff);
    placeLocal(cpuPos, 'O');
    if (checkLocalEnd('O', '🤖 CPU')) return;
    localTurn = 'X';
    setStatus('🎯 Your turn!', 'your-turn');
    setActiveScore('X');
  }, delay);
}

// ── CPU AI ──
function getCPUMove(board, diff) {
  if (diff === 'easy')   return easyMove(board);
  if (diff === 'medium') return Math.random() < .55 ? bestMove(board, 'O') : easyMove(board);
  return bestMove(board, 'O');
}

function easyMove(board) {
  const empty = board.map((v,i) => v===''?i:-1).filter(i=>i>=0);
  return empty[Math.floor(Math.random()*empty.length)];
}

function bestMove(board, player) {
  const opp = player === 'O' ? 'X' : 'O';
  for (let i = 0; i < 9; i++) {
    if (board[i]) continue;
    board[i] = player; if (checkWinner(board, player)) { board[i]=''; return i; } board[i]='';
  }
  for (let i = 0; i < 9; i++) {
    if (board[i]) continue;
    board[i] = opp; if (checkWinner(board, opp)) { board[i]=''; return i; } board[i]='';
  }
  // Prefer center, then corners, then minimax
  if (!board[4]) return 4;
  const corners = [0,2,6,8].filter(i=>!board[i]);
  if (corners.length) return corners[Math.floor(Math.random()*corners.length)];
  let best=-Infinity, move=-1;
  for (let i=0; i<9; i++) {
    if (board[i]) continue;
    board[i]=player;
    const s=minimax(board,0,false,player,opp);
    board[i]='';
    if (s>best) { best=s; move=i; }
  }
  return move!==-1 ? move : easyMove(board);
}

function minimax(board, depth, isMax, ai, human) {
  if (checkWinner(board, ai))    return 10-depth;
  if (checkWinner(board, human)) return depth-10;
  if (!board.includes(''))       return 0;
  if (isMax) {
    let best=-Infinity;
    for (let i=0;i<9;i++) { if(board[i])continue; board[i]=ai; best=Math.max(best,minimax(board,depth+1,false,ai,human)); board[i]=''; }
    return best;
  } else {
    let best=Infinity;
    for (let i=0;i<9;i++) { if(board[i])continue; board[i]=human; best=Math.min(best,minimax(board,depth+1,true,ai,human)); board[i]=''; }
    return best;
  }
}

// ═══════════════════════════════════════════════════════
//  MODE: ONLINE
// ═══════════════════════════════════════════════════════
function handleOnlineMove(pos) {
  if (!room || !mySymbol) return;
  socket.emit('move', { room, pos, player: mySymbol });
}

function getJoinLink() {
  // Use the room variable directly — more reliable than reading DOM text
  const code = room || document.getElementById('roomCode').textContent;
  return `${window.location.origin}/join/${code}`;
}

function copyLink() {
  const link = getJoinLink();
  if (navigator.clipboard) {
    navigator.clipboard.writeText(link)
      .then(() => showToast('Link copied! ✓', '#10b981'))
      .catch(() => fallbackCopy(link));
  } else fallbackCopy(link);
}

function fallbackCopy(text) {
  const el = document.createElement('textarea');
  el.value = text; el.style.cssText = 'position:fixed;opacity:0;';
  document.body.appendChild(el); el.focus(); el.select();
  try { document.execCommand('copy'); showToast('Link copied! ✓', '#10b981'); }
  catch { showToast('Copy failed — share manually'); }
  document.body.removeChild(el);
}

function shareLink() {
  const link = getJoinLink();
  const code = document.getElementById('roomCode').textContent;
  navigator.share?.({ title: 'Join my Tic Tac Toe!', text: `Room: ${code}`, url: link }).catch(()=>{});
}

function createRoom() { socket.emit('create_room'); }

function joinRoom() {
  const code = document.getElementById('roomInput').value.trim().toUpperCase();
  if (!code) { showToast('Please enter a room code'); return; }
  socket.emit('join', { room: code });
}

function copyGameLink() {
  const link = `${window.location.origin}/join/${room}`;
  if (navigator.clipboard) {
    navigator.clipboard.writeText(link)
      .then(() => showToast('Link copied! ✓', '#10b981'))
      .catch(() => fallbackCopy(link));
  } else fallbackCopy(link);
}

function shareGameLink() {
  navigator.share?.({
    title: 'Join my Tic Tac Toe!',
    text: `Room: ${room}`,
    url: `${window.location.origin}/join/${room}`
  }).catch(() => {});
}

function showGameRoomBar() {
  if (!room) return;
  const link = `${window.location.origin}/join/${room}`;
  document.getElementById('gameRoomCode').textContent = room;
  const a = document.getElementById('gameRoomLinkA');
  a.href = link; a.textContent = link;
  document.getElementById('gameRoomLink').style.display = 'block';
  if (navigator.share) document.getElementById('grbShare').style.display = 'inline-flex';
  document.getElementById('gameRoomBar').style.display = 'block';
}

function hideGameRoomBar() {
  document.getElementById('gameRoomBar').style.display = 'none';
}

// ── Play Again ──
function playAgain() {
  hideOverlay();
  if (gameMode === 'cpu') {
    localBoard=Array(9).fill(''); localTurn='X'; gameActive=true;
    clearBoard(); setStatus('🎯 Your turn!','your-turn'); setActiveScore('X');
  } else if (gameMode === 'local') {
    localBoard=Array(9).fill(''); localTurn='X'; gameActive=true;
    clearBoard();
    document.getElementById('playerBadge').innerHTML=`Turn: <span class="symbol-x">✗ X</span>`;
    setStatus('✗ X goes first!','your-turn'); setActiveScore('X');
  } else if (gameMode === 'online') {
    // Room is gone after game_over — go back to lobby to create/join fresh
    gameMode = null; gameActive = false; mySymbol = ''; room = '';
    document.getElementById('roomInfo').style.display = 'none';
    document.getElementById('joinLinkWrap').style.display = 'none';
    document.getElementById('howToJoin').style.display = 'none';
    document.getElementById('waitingMsg').style.display = 'none';
    document.getElementById('roomCode').textContent = '';
    document.getElementById('inlineCode').textContent = '------';
    hideGameRoomBar();
    const bar = document.getElementById('statusBar');
    bar.style.borderRadius=''; bar.style.minWidth=''; bar.style.padding='';
    showSection('onlineLobby');
    switchTab('host');
  }
}

// ═══════════════════════════════════════════════════════
//  GAME LOGIC
// ═══════════════════════════════════════════════════════
function checkWinner(board, player) {
  return WIN_COMBOS.some(c => c.every(i => board[i] === player));
}

// ═══════════════════════════════════════════════════════
//  SOCKET EVENTS
// ═══════════════════════════════════════════════════════
socket.on('room_created', (data) => {
  room = data.room;

  // Set the room code text
  document.getElementById('roomCode').textContent = room;

  // Build and set the join link
  const link = `${window.location.origin}/join/${room}`;
  const linkEl = document.getElementById('joinLink');
  linkEl.href = link;
  linkEl.textContent = link;

  // Show the info box and link
  document.getElementById('roomInfo').style.display = 'block';
  document.getElementById('joinLinkWrap').style.display = 'block';

  // Stay on lobby, make sure host tab is active
  switchTab('host');
  showSection('onlineLobby');

  showToast('Room created! 🎉 Share the link', '#10b981');
});

socket.on('player_assigned', (data) => {
  mySymbol = data.symbol;
  room = room || AUTO_JOIN_ROOM;
  gameMode = 'online';
  gameActive = false; // not active until both players present (update event starts it)

  document.getElementById('modeBadge').textContent = '🌐 Online';
  document.getElementById('playerBadge').innerHTML = mySymbol === 'X'
    ? `You: <span class="symbol-x">✗ X</span>`
    : `You: <span class="symbol-o">○ O</span>`;
  document.getElementById('labelX').textContent = mySymbol === 'X' ? 'You (X)' : 'Opponent';
  document.getElementById('labelO').textContent = mySymbol === 'O' ? 'You (O)' : 'Opponent';
  updateScoreUI();

  if (mySymbol === 'X') {
    // Host — stay in lobby, show "waiting for opponent" below the link box
    document.getElementById('waitingMsg').style.display = 'flex';
  } else {
    // Guest (Player O) — go straight to the game board
    clearBoard(); hideOverlay();
    showSection('game');
    const bar = document.getElementById('statusBar');
    bar.innerHTML = `
      <div class="waiting-screen">
        <div class="waiting-anim">
          <div class="ring"></div><div class="ring"></div><div class="ring"></div>
        </div>
        <div>⏳ Waiting for game to start…</div>
      </div>`;
    bar.className = 'waiting';
    bar.style.borderRadius = '16px';
    bar.style.minWidth = 'unset';
    bar.style.padding = '12px';
  }
});

socket.on('update', (data) => {
  if (data.room) room = data.room;

  // Both players are now connected — move everyone to the game board
  if (gameMode === 'online' && document.getElementById('game').style.display !== 'block') {
    clearBoard(); hideOverlay();
    showSection('game');
    scores = { X: 0, O: 0 };
    updateScoreUI();
    document.getElementById('waitingMsg').style.display = 'none';
    showGameRoomBar();
    showToast('Opponent joined! Game starting 🎮', '#10b981');
  }

  gameActive = true;

  // Reset status bar inline styles
  const bar = document.getElementById('statusBar');
  bar.style.borderRadius = '';
  bar.style.minWidth = '';
  bar.style.padding = '';

  renderBoard(data.board);
  if (data.turn === mySymbol) {
    setStatus('🎯 Your turn!', 'your-turn');
  } else {
    setStatus("⏳ Opponent's turn", '');
  }
  setActiveScore(data.turn);
});

socket.on('game_over', (data) => {
  const bar = document.getElementById('statusBar');
  bar.style.borderRadius=''; bar.style.minWidth=''; bar.style.padding='';
  renderBoard(data.board); gameActive = false;
  if (data.winner === 'Draw') {
    showOverlay('🤝', "It's a Draw!", 'A perfectly balanced game.', false);
  } else {
    highlightWin(data.board, data.winner);
    bumpScore(data.winner);
    const iWon = data.winner === mySymbol;
    showOverlay(
      iWon ? '🏆' : '😔',
      iWon ? 'You Win!' : 'You Lose!',
      iWon ? `Congratulations, Player ${data.winner}!` : `Player ${data.winner} wins.`,
      iWon
    );
  }
});

socket.on('room_full',  () => showToast('Room is full! (2 players max)'));
socket.on('status', (data) => {
  // If we're in the game, show in status bar; otherwise show toast
  const bar = document.getElementById('statusBar');
  bar.style.borderRadius=''; bar.style.minWidth=''; bar.style.padding='';
  if (document.getElementById('game').style.display === 'block') {
    setStatus(data.message, '');
  }
  if (data.message.toLowerCase().includes('not found'))
    showToast('Room not found — check the code!', '#f59e0b');
  if (data.message.toLowerCase().includes('disconnected')) {
    showToast('Opponent disconnected 😢', '#f59e0b');
    // Go back to lobby after disconnect
    setTimeout(() => backToMenu(), 2000);
  }
  if (data.message.toLowerCase().includes('valid room'))
    showToast('Please enter a room code', '#f59e0b');
});
socket.on('disconnect', () => showToast('Connection lost. Reconnecting…', '#f59e0b'));
socket.on('connect', () => {
  if (room && mySymbol && gameMode === 'online') showToast('Reconnected! ✓', '#10b981');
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
    return any(all(board[i] == player for i in c) for c in WIN_COMBOS)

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
    return render_template_string(HTML, auto_join_room=room_code.upper())

# ---------------------------------------------------------------------------
# SOCKET EVENTS
# ---------------------------------------------------------------------------
@socketio.on("create_room")
def on_create_room():
    room = generate_room_code()
    sid  = request.sid
    rooms[room] = {"board": [""]*9, "turn": "X", "players": {sid: "X"}}
    join_room(room)
    emit("room_created",    {"room": room})
    emit("player_assigned", {"symbol": "X"})
    emit("update", {"board": rooms[room]["board"], "turn": "X", "room": room})

@socketio.on("join")
def on_join(data):
    if not isinstance(data, dict): return
    room = str(data.get("room", "")).strip().upper()
    if not room:
        emit("status", {"message": "Please enter a valid room code."}); return
    sid = request.sid
    if room not in rooms:
        emit("status", {"message": "Room not found. Ask your friend to create a room first."}); return
    game = rooms[room]
    if sid in game["players"]:
        emit("update", {"board": game["board"], "turn": game["turn"], "room": room}); return
    if len(game["players"]) >= 2:
        emit("room_full"); return
    symbol = "X" if "X" not in game["players"].values() else "O"
    game["players"][sid] = symbol
    join_room(room)
    emit("player_assigned", {"symbol": symbol})
    emit("update", {"board": game["board"], "turn": game["turn"], "room": room}, to=room)

@socketio.on("move")
def on_move(data):
    if not isinstance(data, dict): return
    room = str(data.get("room", "")).strip().upper()
    pos  = data.get("pos")
    sid  = request.sid
    if not room or not isinstance(pos, int) or not (0 <= pos <= 8): return
    game = rooms.get(room)
    if not game: return
    player = game["players"].get(sid)
    if not player or player != game["turn"] or game["board"][pos] != "": return
    game["board"][pos] = player
    if check_winner(game["board"], player):
        emit("game_over", {"board": game["board"], "winner": player}, to=room)
        rooms.pop(room, None); return
    if "" not in game["board"]:
        emit("game_over", {"board": game["board"], "winner": "Draw"}, to=room)
        rooms.pop(room, None); return
    game["turn"] = "O" if player == "X" else "X"
    emit("update", {"board": game["board"], "turn": game["turn"], "room": room}, to=room)

@socketio.on("disconnect")
def on_disconnect():
    sid = request.sid
    for room_code, game in list(rooms.items()):
        if sid in game["players"]:
            emit("status", {"message": "Opponent disconnected. Game over."}, to=room_code)
            rooms.pop(room_code, None); break

# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port, debug=False)