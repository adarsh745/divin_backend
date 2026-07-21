from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base
from app.routes import auth
from fastapi import WebSocket, WebSocketDisconnect
from app.websocket.manager import manager
from app.routes.payment import router as payment_router
import json


# Initialize the database tables
# In real application production, you might want to use Alembic migrations.
try:
    Base.metadata.create_all(bind=engine)
except Exception as e:
    print(f"Warning: Could not create tables on startup. Ensure database exists and is running. Details: {e}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION
)

# Set CORS origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register routes
app.include_router(auth.router, prefix="/api/v1")

#payment
app.include_router(payment_router, prefix="/api/v1")

#socket implimentation
@app.websocket("/ws")
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    await manager.connect(websocket)
    print("A client connected")

    try:
        while True:
            data = await websocket.receive_text()

            message = json.loads(data)
            print(message)

            if message.get("type") == "join":
                user_id = message["user_id"]

                manager.add_user(user_id, websocket)

                print(f"User {user_id} connected")
                print(manager.active_connections)

    except WebSocketDisconnect:
        print("Client disconnected")

        if "user_id" in locals():
            manager.remove_user(user_id)
            print(f"Removed user {user_id}")

@app.get("/")
def read_root():
    return {"message": f"Welcome to {settings.PROJECT_NAME}"}
