# RideSafe - 骑行盲区实时警报系统

> 南客松 S2 黑客松参赛项目 | `#flux-nankesong-s2`

RideSafe 是一套面向骑行者的实时盲区警报系统。通过影石 X5 360° 全景摄像头采集周围环境画面，RDK X5 开发板运行 YOLO 目标检测算法识别接近车辆，将威胁信息实时推送到骑行者的手机 HUD 或 AR 眼镜，以视觉警报和音频提示帮助骑行者感知盲区来车。

## 在线演示

手机浏览器打开后进入「场景演示模式」即可体验完整的 HUD 警报效果（无需硬件设备）。

**本地运行演示：**

```bash
pip install websockets
cd cycling-safety-hud
python mock_server.py
# 浏览器打开 http://localhost:8080
```

## 系统架构

```
影石 X5 360° 摄像头
       │ USB UVC
       ▼
RDK X5 开发板（Ubuntu）
┌─────────────────────┐
│  视频流获取           │
│  YOLO 目标检测        │
│  威胁评估算法         │
│  WebSocket Server    │
│  端口: 8765          │
└─────────┬───────────┘
          │ WiFi (WebSocket JSON)
          ▼
  ┌───────────────────┐
  │ 方案A: 安卓手机     │──BLE──▶ Rokid AR 眼镜（AR 视觉叠加 + TTS）
  │ 方案B: 手机浏览器   │──────▶ PWA 全屏 HUD（Web Audio + TTS）
  └───────────────────┘
```

## 技术栈

### 手机端 HUD Web App（`cycling-safety-hud/`）

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | HTML5 + CSS3 + Vanilla JS | 零依赖，纯原生实现 |
| 实时通信 | WebSocket | 双向通信，延迟 <50ms |
| 音频引擎 | Web Audio API | 程序化生成 beep 警报音（800/1000/1200Hz） |
| 语音播报 | Web Speech API (TTS) | 中文语音播报来车方向和距离 |
| 屏幕常亮 | Wake Lock API | iOS 16.4+ / Android Chrome 支持 |
| 离线 | PWA + Service Worker | 添加到主屏幕可全屏运行，支持离线缓存 |
| 模拟测试 | Python + websockets | 模拟开发板推送随机警报数据 |

### AR 眼镜方案（方案 A）

| 层级 | 技术 | 说明 |
|------|------|------|
| 平台 | Android (Kotlin) | minSdk 26 (Android 8.0+) |
| AR SDK | Rokid CXR-M SDK 1.0.4 | BLE 连接 + Custom View JSON 布局 |
| 通信 | Java-WebSocket 1.5.6 | 连接开发板 WebSocket Server |
| 序列化 | Gson 2.10.1 | JSON 解析 |
| 并发 | Kotlin Coroutines 1.7.3 | 异步处理 |

### 开发板端（队友负责）

| 层级 | 技术 | 说明 |
|------|------|------|
| 硬件 | RDK X5 开发板 + 影石 X5 360° 摄像头 | USB UVC 接入 |
| 检测 | YOLO 目标检测 | 识别小汽车、卡车、摩托车、自行车 |
| 推送 | WebSocket Server (端口 8765) | JSON 格式实时推送 |

## 项目结构

```
.
├── cycling-safety-hud/            # 手机端 HUD Web App（已部署可用）
│   ├── index.html                 # 主页面：设置页 + HUD + 演示面板
│   ├── css/hud.css                # 深色 HUD 样式、动画、响应式布局
│   ├── js/
│   │   ├── app.js                 # 主逻辑：启动/停止/警报处理/演示模式
│   │   ├── websocket.js           # WebSocket 自动重连客户端
│   │   ├── hud.js                 # HUD 渲染：方向箭头/距离/颜色/闪烁
│   │   ├── audio.js               # Web Audio beep + TTS 语音引擎
│   │   └── wakelock.js            # 屏幕常亮管理
│   ├── manifest.json              # PWA 配置
│   ├── sw.js                      # Service Worker 离线缓存
│   └── mock_server.py             # 模拟测试服务器（HTTP + WebSocket）
├── 方案A-安卓手机+Rokid眼镜.md       # AR 眼镜方案技术文档
├── 方案B-iPhone-WebApp.md           # 手机 Web App 方案技术文档
├── burn_subtitles.py              # 视频字幕烧录工具
├── edit_video.py                  # 视频编辑工具
├── generate_srt.py                # SRT 字幕生成
└── transcribe.py                  # 语音转文字
```

## 通信协议

开发板 → 手机/眼镜 推送的 JSON 格式：

```json
{
  "type": "alert",
  "severity": "high",
  "direction": "left_rear",
  "distance": 3.0,
  "speed": 25.6,
  "object_type": "car",
  "timestamp": 1714550400000
}
```

### 警报分级

| 等级 | 距离 | 视觉 | 音频 | 语音 |
|------|------|------|------|------|
| 低 (low) | >7m | 深绿背景 | 无 | 无 |
| 中 (medium) | 4-6m | 橙色背景 | 单声 beep 800Hz | 无 |
| 高 (high) | 1.5-3m | 红色背景 | 双声 beep 1000Hz | "注意 左后方来车，3米" |
| 紧急 (critical) | <1.5m | 红色闪烁 | 急促4声 1200Hz | "危险！左后方来车" |

### 方向检测

影石 X5 360° 全景覆盖 5 个方向：

```
        正前方（骑行方向）
            ↑
   左侧 ←  🚴  → 右侧
         ↙    ↘
    左后方    右后方
         ↓
       正后方
```

## 快速开始

### 1. 演示模式（无需硬件）

```bash
pip install websockets
cd cycling-safety-hud
python mock_server.py
```

浏览器打开 `http://localhost:8080`，可选择：
- **场景演示模式**：手动触发各种警报场景
- **连接模拟服务器**：IP 填 `localhost`，自动收到随机警报

### 2. 正式部署

1. 在 RDK X5 开发板上启动检测程序（WebSocket Server 端口 8765）
2. 部署 `cycling-safety-hud/` 到开发板或任意 HTTP 服务器
3. 手机连接同一 WiFi，浏览器打开 `http://<IP>:8080`
4. 输入开发板 IP，点击「连接并开始骑行」

## 平台兼容性

| 能力 | iOS Safari | Android Chrome |
|------|-----------|---------------|
| WebSocket | ✅ | ✅ |
| 屏幕常亮 | ✅ iOS 16.4+ | ✅ |
| 全屏 PWA | ✅ | ✅ |
| Web Audio 音效 | ✅ | ✅ |
| TTS 语音 | ✅ | ✅ |
| 振动反馈 | ❌ | ✅ |

## License

MIT
