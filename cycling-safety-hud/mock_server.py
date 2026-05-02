"""
模拟服务器：同时运行 HTTP 静态文件服务 + WebSocket 警报推送
用于本地测试，无需开发板。

使用方法：
    pip install websockets
    python mock_server.py

然后浏览器打开 http://localhost:8080
"""

import asyncio
import json
import random
import time
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

try:
    import websockets
except ImportError:
    print("请先安装 websockets: pip install websockets")
    exit(1)

HTTP_PORT = 8080
WS_PORT = 8765

DIRECTIONS = ["left_rear", "right_rear", "rear", "left", "right"]
SEVERITIES = ["low", "medium", "high", "critical"]
OBJECT_TYPES = ["car", "truck", "motorcycle", "bicycle"]


def make_alert():
    severity = random.choice(SEVERITIES)
    if severity == "low":
        distance = round(random.uniform(7, 10), 1)
    elif severity == "medium":
        distance = round(random.uniform(4, 6), 1)
    elif severity == "high":
        distance = round(random.uniform(1.5, 3), 1)
    else:
        distance = round(random.uniform(0.5, 1), 1)

    return {
        "type": "alert",
        "severity": severity,
        "direction": random.choice(DIRECTIONS),
        "distance": distance,
        "speed": round(random.uniform(15, 50), 1),
        "object_type": random.choice(OBJECT_TYPES),
        "timestamp": int(time.time() * 1000)
    }


async def ws_handler(websocket):
    print(f"[WS] 客户端已连接: {websocket.remote_address}")
    try:
        while True:
            alert = make_alert()
            await websocket.send(json.dumps(alert))
            print(f"  -> {alert['severity']:8s} | {alert['direction']:10s} | {alert['distance']}m | {alert['object_type']}")
            await asyncio.sleep(random.uniform(1.5, 4.0))
    except websockets.ConnectionClosed:
        print(f"[WS] 客户端断开: {websocket.remote_address}")


async def start_ws_server():
    async with websockets.serve(ws_handler, "0.0.0.0", WS_PORT):
        print(f"[WS] WebSocket 服务启动: ws://0.0.0.0:{WS_PORT}")
        await asyncio.Future()


def start_http_server():
    serve_dir = Path(__file__).parent
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(serve_dir), **kwargs)
        def log_message(self, format, *args):
            pass

    httpd = HTTPServer(("0.0.0.0", HTTP_PORT), Handler)
    print(f"[HTTP] 静态文件服务启动: http://0.0.0.0:{HTTP_PORT}")
    httpd.serve_forever()


def get_local_ip():
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


if __name__ == "__main__":
    local_ip = get_local_ip()
    print("=" * 50)
    print("  骑行安全 HUD - 模拟测试服务器")
    print("=" * 50)
    print(f"\n  本机 IP: {local_ip}")
    print(f"  网页地址: http://{local_ip}:{HTTP_PORT}")
    print(f"  WebSocket: ws://{local_ip}:{WS_PORT}")
    print(f"\n  手机连同一 WiFi 后在 Safari 打开上面的网页地址")
    print(f"  IP 输入框填: {local_ip}")
    print("=" * 50 + "\n")

    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()

    asyncio.run(start_ws_server())
