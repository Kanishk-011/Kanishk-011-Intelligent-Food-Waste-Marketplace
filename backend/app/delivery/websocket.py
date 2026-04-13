"""
WebSocket Connection Manager for real-time delivery tracking.

Consumers connect to /ws/track/{mission_id} to receive live courier position updates.
Couriers broadcast their position via REST API, and the manager pushes to connected consumers.
"""

import json
import asyncio
from fastapi import WebSocket, WebSocketDisconnect


class TrackingConnectionManager:
    """Manages WebSocket connections for delivery mission tracking."""

    def __init__(self):
        # mission_id -> list of connected WebSocket clients
        self.active_connections: dict[int, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, mission_id: int):
        """Accept a new WebSocket connection for a mission."""
        await websocket.accept()
        if mission_id not in self.active_connections:
            self.active_connections[mission_id] = []
        self.active_connections[mission_id].append(websocket)

    def disconnect(self, websocket: WebSocket, mission_id: int):
        """Remove a WebSocket connection."""
        if mission_id in self.active_connections:
            self.active_connections[mission_id] = [
                ws for ws in self.active_connections[mission_id] if ws != websocket
            ]
            if not self.active_connections[mission_id]:
                del self.active_connections[mission_id]

    async def broadcast_position(self, mission_id: int, data: dict):
        """Broadcast courier position to all consumers tracking this mission."""
        if mission_id not in self.active_connections:
            return

        message = json.dumps(data)
        dead_connections = []

        for ws in self.active_connections[mission_id]:
            try:
                await ws.send_text(message)
            except Exception:
                dead_connections.append(ws)

        # Clean up dead connections
        for ws in dead_connections:
            self.disconnect(ws, mission_id)


# Singleton manager
tracking_manager = TrackingConnectionManager()
