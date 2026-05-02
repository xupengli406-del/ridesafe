# 方案B：iPhone Web App（PWA 全屏 HUD 警报）

## 概述

使用 iPhone 作为显示终端，通过 Web App（PWA）实现骑行安全警报。手机固定在车把上，全屏显示 HUD 风格的实时警报界面，同时通过音频发出警报。

**适用场景**：Rokid 眼镜方案无法实现时的备选方案，或作为独立的手机端演示。

## 系统架构

```
RDK X5 开发板                     iPhone
┌──────────────┐    WiFi     ┌────────────────────┐
│ 影石X5 摄像头 │            │  Safari 浏览器       │
│              │            │  ┌────────────────┐  │
│ YOLO 检测    │──WebSocket─▸│  │  全屏 HUD App  │  │
│ 威胁评估     │            │  │  ·方向箭头     │  │
│ GPS 记录     │            │  │  ·距离数字     │  │
│              │            │  │  ·颜色警报     │  │
│ WS Server    │            │  │  ·音频引擎     │  │
│ :8765        │            │  └────────────────┘  │
│              │            │                      │
│ HTTP Server  │──静态文件──▸│  屏幕常亮（Wake Lock）│
│ :8080        │            │  🔊 音频警报          │
└──────────────┘            └────────────────────┘
```

## 核心设计思路

**骑行时屏幕永远不休眠**。使用 Wake Lock API 保持屏幕常亮，这是所有骑行 App（Komoot、Strava、Google Maps 骑行模式）的标准做法。这样 WebSocket 连接不会被 iOS 挂起。

## 平台能力

| 能力 | iOS Safari 支持情况 |
|------|-------------------|
| WebSocket 实时通信 | ✅ 前台完美 |
| 屏幕常亮 Wake Lock | ✅ iOS 16.4+ 支持 |
| 全屏模式 | ✅ 支持 |
| Web Audio API 音频 | ✅ 支持（需用户交互触发） |
| 震动 Vibration API | ❌ iOS 不支持 |
| 后台 WebSocket | ❌ iOS 会挂起 |
| 锁屏唤醒 | ❌ 不可能 |

**结论**：前台使用时功能完整（视觉+音频），但不能锁屏或后台。骑行场景下屏幕常亮即可满足需求。

## 通信协议（与方案A相同）

```json
{
  "type": "alert",
  "severity": "high",
  "direction": "left_rear",
  "distance": 3.2,
  "speed": 25.6,
  "object_type": "car",
  "timestamp": 1714550400000
}
```

## 技术实现

### 文件结构

```
cycling-safety-hud/
├── index.html              # 主入口 + PWA manifest 引用
├── css/
│   └── hud.css             # 全屏 HUD 样式（深色背景、高对比度）
├── js/
│   ├── app.js              # 主逻辑：连接管理 + 状态机
│   ├── websocket.js        # WebSocket 连接（自动重连）
│   ├── hud.js              # HUD 渲染：方向指示、颜色、动画
│   ├── audio.js            # 音频引擎：程序化生成警报音
│   └── wakelock.js         # 屏幕常亮管理
├── manifest.json           # PWA 配置（添加到主屏幕）
└── sw.js                   # Service Worker（离线缓存）
```

### 部署方式

开发板同时运行两个服务：
- **HTTP Server（端口 8080）**：托管 Web App 静态文件
- **WebSocket Server（端口 8765）**：推送实时警报数据

手机使用：Safari 打开 `http://<开发板IP>:8080` → 添加到主屏幕 → 全屏 HUD 模式

### 关键代码

#### 屏幕常亮（wakelock.js）

```javascript
let wakeLock = null;

async function requestWakeLock() {
    try {
        wakeLock = await navigator.wakeLock.request('screen');
        console.log('屏幕常亮已启用');
        
        // 页面重新可见时重新获取
        document.addEventListener('visibilitychange', async () => {
            if (document.visibilityState === 'visible' && wakeLock === null) {
                wakeLock = await navigator.wakeLock.request('screen');
            }
        });
    } catch (err) {
        console.error('Wake Lock 失败:', err);
    }
}
```

#### WebSocket 连接（websocket.js）

```javascript
class AlertWebSocket {
    constructor(boardIP, port = 8765) {
        this.url = `ws://${boardIP}:${port}`;
        this.ws = null;
        this.onAlert = null;
        this.reconnectInterval = 2000;
    }

    connect() {
        this.ws = new WebSocket(this.url);
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'alert' && this.onAlert) {
                this.onAlert(data);
            }
        };

        this.ws.onclose = () => {
            console.log('连接断开，2秒后重连...');
            setTimeout(() => this.connect(), this.reconnectInterval);
        };

        this.ws.onerror = () => {
            this.ws.close();
        };
    }

    disconnect() {
        if (this.ws) this.ws.close();
    }
}
```

#### HUD 渲染（hud.js）

```javascript
const SEVERITY_COLORS = {
    safe: { bg: '#000000', text: '#00ff00' },
    low: { bg: '#003300', text: '#00ff00' },
    medium: { bg: '#664400', text: '#ffaa00' },
    high: { bg: '#660000', text: '#ff0000' },
    critical: { bg: '#ff0000', text: '#ffffff' }
};

const DIRECTION_TEXT = {
    left_rear: '← 左后方来车',
    right_rear: '右后方来车 →',
    rear: '↓ 正后方来车',
    left: '← 左侧来车',
    right: '右侧来车 →'
};

function updateHUD(alertData) {
    const colors = SEVERITY_COLORS[alertData.severity];
    const container = document.getElementById('hud-container');
    const directionEl = document.getElementById('direction');
    const distanceEl = document.getElementById('distance');

    // 更新颜色
    container.style.backgroundColor = colors.bg;
    
    // 更新方向
    directionEl.textContent = DIRECTION_TEXT[alertData.direction];
    directionEl.style.color = colors.text;
    
    // 更新距离
    distanceEl.textContent = `${alertData.distance.toFixed(1)}m`;
    
    // 紧急闪烁
    if (alertData.severity === 'critical') {
        container.classList.add('flash');
    } else {
        container.classList.remove('flash');
    }
}

function clearHUD() {
    const container = document.getElementById('hud-container');
    container.style.backgroundColor = '#000000';
    document.getElementById('direction').textContent = '✓ 安全';
    document.getElementById('direction').style.color = '#00ff00';
    document.getElementById('distance').textContent = '';
    container.classList.remove('flash');
}
```

#### 音频警报（audio.js）

```javascript
class AlertAudio {
    constructor() {
        this.ctx = null; // 延迟创建，需要用户交互
    }

    init() {
        this.ctx = new AudioContext();
    }

    // 程序化生成警报音（无需音频文件）
    playBeep(frequency, duration, repeat = 1) {
        if (!this.ctx) return;
        
        for (let i = 0; i < repeat; i++) {
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            
            osc.connect(gain);
            gain.connect(this.ctx.destination);
            
            osc.frequency.value = frequency;
            osc.type = 'square';
            
            const startTime = this.ctx.currentTime + i * (duration + 0.1);
            gain.gain.setValueAtTime(0.5, startTime);
            gain.gain.exponentialRampToValueAtTime(0.01, startTime + duration);
            
            osc.start(startTime);
            osc.stop(startTime + duration);
        }
    }

    // 分级警报音
    playAlert(severity) {
        switch (severity) {
            case 'low':
                // 无声音
                break;
            case 'medium':
                this.playBeep(800, 0.15, 1);    // 单声短beep
                break;
            case 'high':
                this.playBeep(1000, 0.12, 2);   // 双声beep-beep
                break;
            case 'critical':
                this.playBeep(1200, 0.1, 4);    // 急促连续beep
                break;
        }
    }

    // 语音播报（Web Speech API）
    speak(text) {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'zh-CN';
        utterance.rate = 1.5; // 加快语速
        speechSynthesis.speak(utterance);
    }
}
```

#### 主逻辑（app.js）

```javascript
let ws, audio, lastAlertTime = 0;
const DEBOUNCE_MS = 500;
const CLEAR_DELAY_MS = 3000;
let clearTimer = null;

async function startRide() {
    // 初始化音频（需要在用户点击后调用）
    audio = new AlertAudio();
    audio.init();
    
    // 屏幕常亮
    await requestWakeLock();
    
    // 全屏
    document.documentElement.requestFullscreen?.();
    
    // 连接开发板
    const boardIP = document.getElementById('ip-input').value;
    ws = new AlertWebSocket(boardIP);
    ws.onAlert = handleAlert;
    ws.connect();
    
    document.getElementById('setup').style.display = 'none';
    document.getElementById('hud-container').style.display = 'flex';
}

function handleAlert(data) {
    const now = Date.now();
    
    // 防抖
    if (now - lastAlertTime < DEBOUNCE_MS) return;
    lastAlertTime = now;
    
    // 过滤远距离
    if (data.distance > 15) return;
    
    // 更新 HUD
    updateHUD(data);
    
    // 音频警报
    audio.playAlert(data.severity);
    
    // 高威胁语音播报
    if (data.severity === 'high' || data.severity === 'critical') {
        const dirText = DIRECTION_TEXT[data.direction].replace(/[←→↓]/g, '');
        audio.speak(`注意${dirText}，${data.distance.toFixed(0)}米`);
    }
    
    // 自动恢复安全状态
    clearTimeout(clearTimer);
    clearTimer = setTimeout(clearHUD, CLEAR_DELAY_MS);
}

function stopRide() {
    ws?.disconnect();
    document.exitFullscreen?.();
    document.getElementById('setup').style.display = 'flex';
    document.getElementById('hud-container').style.display = 'none';
}
```

#### HTML 主页面（index.html）

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black">
    <title>骑行安全 HUD</title>
    <link rel="manifest" href="manifest.json">
    <link rel="stylesheet" href="css/hud.css">
</head>
<body>
    <!-- 设置页面 -->
    <div id="setup">
        <h1>🚴 骑行安全 HUD</h1>
        <input id="ip-input" type="text" placeholder="开发板 IP 地址" value="192.168.1.100">
        <button onclick="startRide()">开始骑行</button>
    </div>

    <!-- HUD 显示 -->
    <div id="hud-container" style="display:none">
        <div id="direction">✓ 安全</div>
        <div id="distance"></div>
        <div id="event-count">事件: 0</div>
    </div>

    <script src="js/wakelock.js"></script>
    <script src="js/websocket.js"></script>
    <script src="js/hud.js"></script>
    <script src="js/audio.js"></script>
    <script src="js/app.js"></script>
</body>
</html>
```

#### HUD 样式（css/hud.css）

```css
* { margin: 0; padding: 0; box-sizing: border-box; }

body {
    background: #000;
    color: #fff;
    font-family: -apple-system, sans-serif;
    height: 100vh;
    overflow: hidden;
}

#setup {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100vh;
    gap: 20px;
}

#setup h1 { font-size: 24px; }

#setup input {
    font-size: 18px;
    padding: 12px 20px;
    border-radius: 8px;
    border: 1px solid #333;
    background: #111;
    color: #fff;
    text-align: center;
    width: 80%;
}

#setup button {
    font-size: 20px;
    padding: 16px 48px;
    border-radius: 12px;
    border: none;
    background: #00aa00;
    color: #fff;
    font-weight: bold;
    cursor: pointer;
}

#hud-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100vh;
    transition: background-color 0.3s ease;
}

#direction {
    font-size: 36px;
    font-weight: bold;
    text-align: center;
    transition: color 0.3s ease;
}

#distance {
    font-size: 72px;
    font-weight: bold;
    margin-top: 20px;
}

#event-count {
    position: fixed;
    top: 20px;
    right: 20px;
    font-size: 14px;
    color: #666;
}

/* 紧急闪烁动画 */
@keyframes flash {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}

.flash {
    animation: flash 0.5s infinite;
}
```

## HUD 交互设计

### 视觉警报（手机在车把上）

```
┌─────────────────────────────────┐
│                    事件: 3       │
│                                 │
│                                 │
│       ← 左后方来车               │  ← 方向指示（大字）
│                                 │
│           3.2m                  │  ← 距离（超大字）
│                                 │
│                                 │
└─────────────────────────────────┘
  背景色 = 威胁等级颜色（红/橙/绿/黑）
```

- 方向箭头指示来车方向
- 背景色一眼看出威胁等级
- 距离数字巨大，骑行中扫一眼就能看清
- 紧急时全屏闪烁

### 音频警报（手机在口袋也有效）

| 等级 | 音效 | 语音 |
|------|------|------|
| low | 无 | 无 |
| medium | 单声 beep（800Hz） | 无 |
| high | 双声 beep（1000Hz） | "注意 左后方来车 3米" |
| critical | 急促4声 beep（1200Hz） | "危险！左后方！" |

## 优势与限制

### 优势
- ✅ 不需要任何开发者账号或审核
- ✅ 开发速度最快（纯 HTML/CSS/JS）
- ✅ iPhone/iPad/Android/任何有浏览器的设备都能用
- ✅ 即时部署（开发板托管静态文件即可）
- ✅ 视觉 + 音频 + 语音合成全支持

### 限制
- ❌ iOS 不支持震动（Vibration API）
- ❌ 锁屏/后台时不工作（但骑行时本就不该锁屏）
- ❌ 需要手机固定在车把上才能看到视觉警报
- ❌ 不如 AR 眼镜解放双手

## 开发步骤

| 步骤 | 内容 | 预计时间 |
|------|------|---------|
| 1 | HTML + CSS 基础布局 | 30分钟 |
| 2 | Wake Lock + 全屏模式 | 15分钟 |
| 3 | WebSocket 连接（自动重连） | 30分钟 |
| 4 | HUD 渲染逻辑 | 1小时 |
| 5 | 音频引擎（Web Audio + Speech） | 1小时 |
| 6 | 模拟数据测试 | 30分钟 |
| 7 | 与开发板联调 | 1小时 |
| 8 | 日光下可读性测试 + 调优 | 持续 |

**总计：约 5 小时可完成原型**

## 测试方法

### 模拟 WebSocket Server（Python，电脑上跑）

```python
import asyncio
import websockets
import json
import random
import time

async def mock_alerts(websocket):
    directions = ["left_rear", "right_rear", "rear", "left", "right"]
    severities = ["low", "medium", "high", "critical"]
    
    while True:
        alert = {
            "type": "alert",
            "severity": random.choice(severities),
            "direction": random.choice(directions),
            "distance": round(random.uniform(1.5, 12.0), 1),
            "speed": round(random.uniform(15, 45), 1),
            "object_type": "car",
            "timestamp": int(time.time() * 1000)
        }
        await websocket.send(json.dumps(alert))
        await asyncio.sleep(random.uniform(1, 4))

async def main():
    async with websockets.serve(mock_alerts, "0.0.0.0", 8765):
        print("模拟服务器启动: ws://0.0.0.0:8765")
        await asyncio.Future()

asyncio.run(main())
```

手机连接同一 WiFi，Safari 打开 `http://<电脑IP>:8080`，即可看到模拟警报效果。
