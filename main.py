from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, List
import json
from datetime import datetime

app = FastAPI()

# Store active connections per room
rooms: Dict[str, List[WebSocket]] = {}


@app.websocket("/ws/{room_name}/{user_name}")
async def websocket_endpoint(websocket: WebSocket, room_name: str, user_name: str):
    await websocket.accept()

    # Add user to room
    if room_name not in rooms:
        rooms[room_name] = []
    rooms[room_name].append(websocket)

    # JOIN message
    join_message = {
        "type": "join",
        "sender": user_name,
        "room": room_name,
        "message": f"{user_name} joined the room",
        "timestamp": datetime.utcnow().isoformat()
    }
    await broadcast(room_name, join_message)

    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)

            chat_message = {
                "type": "chat",
                "sender": user_name,
                "room": room_name,
                "message": payload["message"],
                "timestamp": datetime.utcnow().isoformat()
            }

            await broadcast(room_name, chat_message)

    except WebSocketDisconnect:
        # Remove user from room
        rooms[room_name].remove(websocket)

        leave_message = {
            "type": "leave",
            "sender": user_name,
            "room": room_name,
            "message": f"{user_name} left the room",
            "timestamp": datetime.utcnow().isoformat()
        }

        await broadcast(room_name, leave_message)


async def broadcast(room: str, message: dict):
    """Send message to all users in a room"""
    for connection in rooms.get(room, []):
        await connection.send_text(json.dumps(message))
