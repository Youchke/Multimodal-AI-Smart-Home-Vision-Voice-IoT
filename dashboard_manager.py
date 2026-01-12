import socketio
import json
import asyncio
import queue

class DashboardManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DashboardManager, cls).__new__(cls)
            cls._instance.sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')
            cls._instance.state = {
                "led": "OFF",
                "door": "CLOSED",
                "temperature": "N/A",
                "last_command": "Aucune",
                "last_sign": "Aucun",
                "is_verified": False
            }
            cls._instance.logs = []
            cls._instance.update_queue = queue.Queue()
        return cls._instance

    def update_state(self, key, value):
        """Sync way to update state from tools/main loop."""
        self.state[key] = value
        self.update_queue.put(("state", self.state.copy()))

    def add_log(self, source, message):
        """Sync way to add log from tools/main loop."""
        log_entry = {"source": source, "content": message}
        self.logs.append(log_entry)
        if len(self.logs) > 50:
            self.logs.pop(0)
        self.update_queue.put(("log", log_entry))

    async def broadcast_updates(self):
        """Async task to broadcast updates from the queue."""
        while True:
            try:
                while not self.update_queue.empty():
                    upd_type, data = self.update_queue.get_nowait()
                    if upd_type == "state":
                        await self.sio.emit('state_update', data)
                    elif upd_type == "log":
                        await self.sio.emit('new_log', data)
                    self.update_queue.task_done()
            except Exception as e:
                print(f"Broadcast error: {e}")
            await asyncio.sleep(0.1)

    def get_state(self):
        return self.state

    def get_logs(self):
        return self.logs

dashboard_manager = DashboardManager()
