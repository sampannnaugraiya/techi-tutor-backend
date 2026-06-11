from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from typing import List, Dict

app = FastAPI()

# Allow your frontend to talk to the backend smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keep track of active multiplayer connections
class ConnectionManager:
    def __init__(self):
        # Maps room IDs to a list of active player WebSockets
        self.active_rooms: Dict[str, List[WebSocket]] = {}
        # Tracks scores/XP inside rooms
        self.room_scores: Dict[str, Dict[str, int]] = {}

    async def connect(self, websocket: WebSocket, room_id: str, username: str):
        await websocket.accept()
        if room_id not in self.active_rooms:
            self.active_rooms[room_id] = []
            self.room_scores[room_id] = {}
        
        self.active_rooms[room_id].append(websocket)
        self.room_scores[room_id][username] = 0
        
        # Tell everyone in the room that a new challenger arrived
        await self.broadcast_to_room(room_id, {
            "type": "SYSTEM_LOG",
            "message": f"Challenger {username} has established a neural link to Room {room_id}!",
            "scores": self.room_scores[room_id]
        })

    async def disconnect(self, websocket: WebSocket, room_id: str, username: str):
        if room_id in self.active_rooms and websocket in self.active_rooms[room_id]:
            self.active_rooms[room_id].remove(websocket)
        if room_id in self.room_scores and username in self.room_scores[room_id]:
            del self.room_scores[room_id][username]
            
        await self.broadcast_to_room(room_id, {
            "type": "SYSTEM_LOG",
            "message": f"{username} disconnected from the matrix.",
            "scores": self.room_scores[room_id] if room_id in self.room_scores else {}
        })

    async def update_score(self, room_id: str, username: str, points: int):
        if room_id in self.room_scores and username in self.room_scores[room_id]:
            self.room_scores[room_id][username] += points
            await self.broadcast_to_room(room_id, {
                "type": "SCORE_UPDATE",
                "scores": self.room_scores[room_id]
            })

    async def broadcast_to_room(self, room_id: str, data: dict):
        if room_id in self.active_rooms:
            for connection in self.active_rooms[room_id]:
                try:
                    await connection.send_text(json.dumps(data))
                except:
                    # Clear out dead connections safely if they closed unexpectedly
                    pass

manager = ConnectionManager()

# The Live Multiplayer WebSocket Endpoint Route
@app.websocket("/ws/{room_id}/{username}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, username: str):
    await manager.connect(websocket, room_id, username)
    try:
        while True:
            # Listen for incoming data packets sent by players
            raw_data = await websocket.receive_text()
            packet = json.loads(raw_data)
            
            if packet.get("action") == "SCORE_GAIN":
                await manager.update_score(room_id, username, int(packet.get("amount", 20)))
                
            elif packet.get("action") == "CHAT_MESSAGE":
                await manager.broadcast_to_room(room_id, {
                    "type": "CHAT",
                    "sender": username,
                    "message": packet.get("message")
                })
    except WebSocketDisconnect:
        await manager.disconnect(websocket, room_id, username)

# --- Single player API routes ---
@app.post("/api/ask-picture")
async def ask_picture():
    return {"answer": "Single player mode simulation placeholder answer."}

@app.post("/api/extract-text")
async def extract_text():
    return {"text": "Extracted text placeholder."}

@app.post("/api/generate-quiz")
async def generate_quiz():
    return []

@app.post("/api/critic-doodle")
async def critic_doodle():
    return {"critique": "Interesting shapes!"}

@app.post("/api/predict-doom")
async def predict_doom():
    return {"critique": "Task set to high priority status."}