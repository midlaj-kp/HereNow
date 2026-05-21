from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from contextlib import asynccontextmanager

from core.database import init_db
from core.config import settings
from services.auth_service import create_initial_users
from worker.scheduler import start_scheduler
from api.websockets import manager

from api.routers import auth, slots, poll, devices, dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup database
    await init_db()
    # Provision initial users
    await create_initial_users()
    # Start APScheduler background engine
    start_scheduler()
    yield
    # Shutdown routine

app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(slots.router)
app.include_router(poll.router)
app.include_router(devices.router)
app.include_router(dashboard.router)


@app.websocket("/ws/device/{slot_id}")
async def websocket_device_endpoint(websocket: WebSocket, slot_id: str):
    await manager.connect_device(websocket, slot_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_device(websocket, slot_id)

@app.websocket("/ws/room/{room}")
async def websocket_room_endpoint(websocket: WebSocket, room: str):
    await manager.connect_room(websocket, room)
    try:
        while True:
            await websocket.receive_text()
    except (WebSocketDisconnect, RuntimeError):
        # RuntimeError occurs when ESP32 disconnects during connect_room DB setup
        await manager.disconnect_room(websocket, room)

@app.websocket("/ws/dashboard")
async def websocket_dashboard_endpoint(websocket: WebSocket):
    await manager.connect_dashboard(websocket)
    try:
        # Send initial status
        await manager.broadcast_device_status()
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_dashboard(websocket)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
#uvicorn main:app --reload --host 0.0.0.0 --port 8000