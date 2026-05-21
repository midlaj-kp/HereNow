from fastapi import WebSocket
from typing import Dict, List


class ConnectionManager:
    def __init__(self):
        self.active_device_connections: Dict[str, List[WebSocket]] = {}
        self.room_connections: Dict[str, List[WebSocket]] = {}
        self.dashboard_connections: List[WebSocket] = []

    async def connect_dashboard(self, websocket: WebSocket):
        await websocket.accept()
        self.dashboard_connections.append(websocket)
        print(f"[WS] Dashboard monitor connected. Total: {len(self.dashboard_connections)}")

    def disconnect_dashboard(self, websocket: WebSocket):
        if websocket in self.dashboard_connections:
            self.dashboard_connections.remove(websocket)
            print(f"[WS] Dashboard monitor disconnected. Remaining: {len(self.dashboard_connections)}")

    async def connect_device(self, websocket: WebSocket, slot_id: str):
        from services.code_generator_service import get_latest_code
        from models.models import Slot
        import json
        from datetime import timedelta

        await websocket.accept()
        print(f"[WS] Device connected to slot: {slot_id}")
        if slot_id not in self.active_device_connections:
            self.active_device_connections[slot_id] = []
        self.active_device_connections[slot_id].append(websocket)
        
        # Send initial stats
        await self.broadcast_stats(slot_id)
        
        # Send current code if exists and still active
        latest_code = await get_latest_code(slot_id)
        slot = await Slot.get(slot_id)
        if latest_code and slot and slot.is_active:
            expires_at = (latest_code.timestamp + timedelta(minutes=slot.frequency)).isoformat() + "Z"
            msg = json.dumps({
                "type": "code",
                "code": latest_code.code,
                "expires_at": expires_at
            })
            await websocket.send_text(msg)
            
        # Send historical polls
        from models.models import Poll, User
        from beanie import PydanticObjectId
        polls = await Poll.find(Poll.slot_id == slot_id).sort("-timestamp").limit(60).to_list()
        
        history = []
        for poll_record in polls:
            user = await User.find_one(User.username == poll_record.student_id)
            if not user:
                try:
                    user = await User.get(PydanticObjectId(poll_record.student_id))
                except Exception:
                    pass
            student_name = user.full_name if user and user.full_name else poll_record.student_id
            
            history.append({
                "id": str(poll_record.id),
                "student_name": student_name,
                "device_id": "Mobile App",
                "code": poll_record.code,
                "timestamp": poll_record.timestamp.isoformat() + "Z",
                "matched": True
            })
            
        if history:
            msg = json.dumps({
                "type": "poll_history",
                "polls": history
            })
            await websocket.send_text(msg)

    async def connect_room(self, websocket: WebSocket, room: str):
        from models.models import Device, Slot
        await websocket.accept()
        print(f"[WS] Hardware node connected to room: {room}")
        if room not in self.room_connections:
            self.room_connections[room] = []
        self.room_connections[room].append(websocket)
        
        # Mark room as online in DB
        devices = await Device.find(Device.room == room).to_list()
        for d in devices:
            d.is_online = True
            await d.save()
            
        # Notify any monitors for slots in this room, and send current code to the device
        from services.code_generator_service import get_latest_code
        active_slots = await Slot.find(Slot.room == room, Slot.is_active == True).to_list()
        for slot in active_slots:
            await self.broadcast_stats(str(slot.id))
            
            # Instantly push the current code to this hardware node
            latest_code = await get_latest_code(str(slot.id))
            if latest_code:
                try:
                    await websocket.send_text(latest_code.code)
                except Exception:
                    pass
            
        # Notify dashboard
        await self.broadcast_device_status()

    def disconnect_device(self, websocket: WebSocket, slot_id: str):
        if slot_id in self.active_device_connections and websocket in self.active_device_connections[slot_id]:
            self.active_device_connections[slot_id].remove(websocket)

    async def disconnect_room(self, websocket: WebSocket, room: str):
        from models.models import Device, Slot
        if room in self.room_connections and websocket in self.room_connections[room]:
            self.room_connections[room].remove(websocket)
            
            # If no more connections for this room, mark as offline
            if not self.room_connections[room]:
                devices = await Device.find(Device.room == room).to_list()
                for d in devices:
                    d.is_online = False
                    await d.save()
                print(f"[WS] Room {room} is now offline")
                
            # Notify any monitors
            active_slots = await Slot.find(Slot.room == room, Slot.is_active == True).to_list()
            for slot in active_slots:
                await self.broadcast_stats(str(slot.id))
            
            # Notify dashboard
            await self.broadcast_device_status()

    async def broadcast_stats(self, slot_id: str):
        import json
        from models.models import Slot, Poll
        
        slot = await Slot.get(slot_id)
        if not slot: return
        
        # Count online gateways for this specific room
        room_online = 1 if slot.room in self.room_connections and self.room_connections[slot.room] else 0
        
        # Get poll stats
        polls = await Poll.find(Poll.slot_id == slot_id).to_list()
        total_polls = len(polls)
        unique_students = len(set([p.student_id for p in polls]))
        
        msg = json.dumps({
            "type": "stats",
            "active_students": unique_students, 
            "polls_received": total_polls,
            "current_ratio": 0.0, # Placeholder for now
            "gateway_online": bool(room_online)
        })
        
        if slot_id in self.active_device_connections:
            await self._send_to_list(self.active_device_connections[slot_id], msg)

    async def broadcast_code(self, slot_id: str, code: str, room: str = None, frequency: int = 1):
        import json
        from datetime import datetime, timedelta

        # 1. Prepare JSON message for Frontend (Device Monitor)
        expires_at = (datetime.utcnow() + timedelta(minutes=frequency)).isoformat() + "Z"
        frontend_msg = json.dumps({
            "type": "code",
            "code": code,
            "expires_at": expires_at
        })

        # Broadcast to slot-specific connections (Frontend)
        if slot_id in self.active_device_connections:
            await self._send_to_list(self.active_device_connections[slot_id], frontend_msg)
        
        # 2. Broadcast raw string to room-based connections (ESP32 Hardware)
        if room and room in self.room_connections:
            await self._send_to_list(self.room_connections[room], code)

    async def broadcast_poll(self, slot_id: str, poll_record):
        import json
        from models.models import User
        from beanie import PydanticObjectId
        
        user = await User.find_one(User.username == poll_record.student_id)
        if not user:
            try:
                user = await User.get(PydanticObjectId(poll_record.student_id))
            except Exception:
                pass
        
        student_name = user.full_name if user and user.full_name else poll_record.student_id
        
        msg = json.dumps({
            "type": "poll",
            "poll": {
                "id": str(poll_record.id),
                "student_name": student_name,
                "device_id": "Mobile App",
                "code": poll_record.code,
                "timestamp": poll_record.timestamp.isoformat() + "Z",
                "matched": True
            }
        })
        
        if slot_id in self.active_device_connections:
            await self._send_to_list(self.active_device_connections[slot_id], msg)

    async def _send_to_list(self, connections: List[WebSocket], message: str):
        dead_connections = []
        for connection in connections:
            try:
                await connection.send_text(message)
            except Exception:
                dead_connections.append(connection)
        for c in dead_connections:
            if c in connections:
                connections.remove(c)

    async def broadcast_device_status(self):
        import json
        from models.models import Device
        devices = await Device.find_all().to_list()
        # Serialize devices to dict
        device_list = []
        for d in devices:
            device_list.append({
                "device_id": d.device_id,
                "room": d.room,
                "is_online": d.is_online
            })
        
        msg = json.dumps({
            "type": "device_status",
            "devices": device_list,
            "online_count": sum(1 for d in devices if d.is_online)
        })
        await self._send_to_list(self.dashboard_connections, msg)


manager = ConnectionManager()


async def broadcast_code_to_devices(slot_id: str, code: str, room: str = None, frequency: int = 1):
    await manager.broadcast_code(slot_id, code, room, frequency)
