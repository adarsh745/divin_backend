from fastapi import WebSocket, WebSocketDisconnect

class ConnectionManager:
    def __init__(self):
        self.active_connections = {}

    async def connect(self, websocket: WebSocket):
        await websocket.accept()

    def add_user(self, user_id: int, websocket: WebSocket):
        self.active_connections[user_id] = websocket
        print(f"Added user {user_id}")
        print("Connected users:", self.active_connections)

    def remove_user(self, user_id: int):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            print(f"Removed user {user_id}")

    async def send_to_user(self, user_id: int, message: dict):
        websocket = self.active_connections.get(user_id)

        if not websocket:
            print(f"User {user_id} is not connected")
            return

        try:
            print(f"Sending: {message}")
            await websocket.send_json(message)
            print("Message sent successfully")
        except WebSocketDisconnect:
            print(f"User {user_id} disconnected while sending")
            self.remove_user(user_id)
        except Exception as e:
            print(f"WebSocket error: {e}")
            self.remove_user(user_id)

manager = ConnectionManager()