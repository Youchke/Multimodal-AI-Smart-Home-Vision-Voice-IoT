import uvicorn
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import socketio
from dashboard_manager import dashboard_manager
import asyncio
import cv2
import os

# We import tools here to allow UI to trigger them
try:
    from voice_iot_mvp.tools import led_on, led_off, door_open, door_close
except ImportError:
    # Fallback if pathing is weird during standalone test
    def led_on(): print("LED ON")
    def led_off(): print("LED OFF")
    def door_open(): print("DOOR OPEN")
    def door_close(): print("DOOR CLOSE")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sio_asgi_app = socketio.ASGIApp(dashboard_manager.sio, other_asgi_app=app)

static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

# Important: Mount static files AFTER API routes if we wanted a separate index, 
# but here it serves index.html at root.
app.mount("/dashboard", StaticFiles(directory=static_dir, html=True), name="static")

@app.get("/api/state")
async def get_state():
    return dashboard_manager.get_state()

@app.get("/api/logs")
async def get_logs():
    return dashboard_manager.get_logs()

current_frame = None

def set_current_frame(frame):
    global current_frame
    if frame is not None:
        _, buffer = cv2.imencode('.jpg', frame)
        current_frame = buffer.tobytes()

@app.get("/api/video_feed")
async def video_feed():
    async def generate():
        while True:
            if current_frame is not None:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + current_frame + b'\r\n')
            await asyncio.sleep(0.04)

    return Response(generate(), media_type="multipart/x-mixed-replace; boundary=frame")

@dashboard_manager.sio.event
async def connect(sid, environ):
    print(f"Client connected: {sid}")
    await dashboard_manager.sio.emit('state_update', dashboard_manager.get_state(), to=sid)
    await dashboard_manager.sio.emit('initial_logs', dashboard_manager.get_logs(), to=sid)

@dashboard_manager.sio.event
async def manual_control(sid, data):
    print(f"Manual control received: {data}")
    action = data.get("action")
    tools_map = {
        "led_on": led_on,
        "led_off": led_off,
        "door_open": door_open,
        "door_close": door_close
    }
    handler = tools_map.get(action)
    if handler:
        handler()
        # After a manual action, we need to broadcast the state change
        await dashboard_manager.emit_state_update()

async def start_server():
    # Start the broadcast task
    asyncio.create_task(dashboard_manager.broadcast_updates())
    
    config = uvicorn.Config(sio_asgi_app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    asyncio.run(start_server())
