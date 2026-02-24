from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, join_room, emit
import random
import string

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# room data
rooms = {}

# ---------- HTML PAGE ----------
HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Online Tic Tac Toe</title>
<script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>

<style>
body{
    font-family:Arial;
    text-align:center;
    background:#0f172a;
    color:white;
}
#board{
    display:grid;
    grid-template-columns:repeat(3,100px);
    gap:10px;
    justify-content:center;
    margin:20px auto;
}
.cell{
    width:100px;
    height:100px;
    background:#1e293b;
    font-size:40px;
    display:flex;
    align-items:center;
    justify-content:center;
    cursor:pointer;
    border-radius:12px;
}
input,button{
    padding:10px;
    margin:5px;
}
</style>
</head>

<body>

<h1>🌐 Online Tic Tac Toe</h1>

<input id="room" placeholder="Enter Room Code">
<button onclick="createRoom()">Create Room</button>
<button onclick="joinRoom()">Join Room</button>

<h3 id="roomInfo"></h3>

<h2 id="player"></h2>

<div id="board"></div>
<h2 id="status"></h2>

<script>
const socket = io();
let room="";
let mySymbol="";

const boardDiv=document.getElementById("board");

for(let i=0;i<9;i++){
    const cell=document.createElement("div");
    cell.className="cell";
    cell.onclick=()=>move(i);
    boardDiv.appendChild(cell);
}

function joinRoom(){
    room=document.getElementById("room").value.trim();
    if(!room){
        alert("Please enter a room code.");
        return;
    }
    socket.emit("join",{room:room});
}

function createRoom(){
    socket.emit("create_room");
}

function move(pos){
    if(!room || !mySymbol){
        return;
    }
    socket.emit("move",{room:room,pos:pos,player:mySymbol});
}

socket.on("player_assigned",(data)=>{
    mySymbol=data.symbol;
    document.getElementById("player").innerText =
        "You are Player: "+mySymbol;
});

socket.on("update",(game)=>{
    updateBoard(game.board);
    document.getElementById("status").innerText =
        "Turn: "+game.turn;
});

socket.on("game_over",(data)=>{
    updateBoard(data.board);
    document.getElementById("status").innerText =
        data.winner==="Draw" ?
        "Draw Game!" :
        data.winner+" Wins!";
});

socket.on("room_full",()=>{
    alert("Room already has 2 players!");
});

socket.on("room_created",(data)=>{
    room=data.room;
    document.getElementById("room").value=room;
    document.getElementById("roomInfo").innerText =
        "Room Created: "+room+" (share this code with your friend)";
    socket.emit("join",{room:room});
});

socket.on("status",(data)=>{
    document.getElementById("status").innerText=data.message;
});

function updateBoard(board){
    document.querySelectorAll(".cell")
        .forEach((c,i)=>c.innerText=board[i]);
}
</script>

</body>
</html>
"""

# ---------- GAME LOGIC ----------

WIN = [
    [0,1,2],[3,4,5],[6,7,8],
    [0,3,6],[1,4,7],[2,5,8],
    [0,4,8],[2,4,6]
]

def check_winner(board, player):
    return any(all(board[i]==player for i in c) for c in WIN)


@app.route("/")
def index():
    return render_template_string(HTML)


# ---------- SOCKET EVENTS ----------

def generate_room_code(length=6):
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choice(chars) for _ in range(length))
        if code not in rooms:
            return code


@socketio.on("create_room")
def on_create_room():
    room = generate_room_code()
    rooms[room] = {
        "board": [""] * 9,
        "turn": "X",
        "players": {}
    }
    emit("room_created", {"room": room})

@socketio.on("join")
def on_join(data):
    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()
    if not room:
        emit("status", {"message": "Please enter a valid room code."})
        return

    sid = request.sid

    if room not in rooms:
        rooms[room] = {
            "board":[""]*9,
            "turn":"X",
            "players":{}
        }

    game = rooms[room]

    # limit 2 players
    if len(game["players"]) >= 2:
        emit("room_full")
        return

    # assign symbol
    symbol = "X" if "X" not in game["players"].values() else "O"
    game["players"][sid] = symbol

    join_room(room)

    emit("player_assigned", {"symbol":symbol})
    emit("update", game, to=room)


@socketio.on("move")
def on_move(data):
    if not isinstance(data, dict):
        return

    room = str(data.get("room", "")).strip()
    pos = data.get("pos")
    sid = request.sid

    if not room:
        return

    if not isinstance(pos, int) or pos < 0 or pos > 8:
        return

    game = rooms.get(room)
    if not game:
        return

    player = game["players"].get(sid)

    # validate turn
    if player != game["turn"]:
        return

    if game["board"][pos] != "":
        return

    game["board"][pos] = player

    # winner
    if check_winner(game["board"], player):
        emit("game_over",
             {"board":game["board"],"winner":player},
             to=room)
        rooms.pop(room)
        return

    # draw
    if "" not in game["board"]:
        emit("game_over",
             {"board":game["board"],"winner":"Draw"},
             to=room)
        rooms.pop(room)
        return

    # next turn
    game["turn"] = "O" if player=="X" else "X"
    emit("update", game, to=room)


# ---------- RUN ----------
if __name__ == "__main__":
    socketio.run(app, debug=True)