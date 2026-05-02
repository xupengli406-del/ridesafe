# RideSafe 方案A - 安卓手机 + Rokid AR 眼镜

## 产品概述

RideSafe 方案A 通过 Rokid AR 眼镜为骑行者提供沉浸式盲区警报。安卓手机作为中转层，一边通过 WiFi 接收开发板的威胁检测数据，一边通过蓝牙将 AR 视觉和语音警报推送到 Rokid Glasses。骑行者无需低头看手机，视线前方的 AR 叠加直接显示来车方向和距离。

### 相比方案B（手机 HUD）的优势

| 对比项 | 方案A（Rokid 眼镜） | 方案B（手机 HUD） |
|--------|-------------------|------------------|
| 视线 | 无需低头，AR 叠加在视野中 | 需要扫一眼车把上的手机 |
| 双手 | 完全解放 | 手机需固定在车把 |
| 音频 | 眼镜扬声器直接播报 | 需要耳机或手机外放 |
| 部署复杂度 | 需要安卓手机 + Rokid SDK | 任何浏览器即可 |

---

## 系统架构

```
影石 X5 360 摄像头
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
          │ WiFi (WebSocket)
          ▼
安卓手机（中转 App）
┌─────────────────────┐
│  WebSocket 客户端    │──── 接收检测数据
│  AlertProcessor      │──── 防抖/过滤/分级
│  CXR-M SDK           │──── 控制眼镜
│  Foreground Service  │──── 保持后台运行
└─────────┬───────────┘
          │ BLE + Bluetooth Audio
          ▼
Rokid Glasses（AR 显示终端）
┌─────────────────────┐
│  Custom View 渲染    │──── 方向箭头 + 距离 + 背景色
│  TTS 语音播报        │──── "注意，左后方来车，3米"
│  眼镜扬声器          │──── 提示音
└─────────────────────┘
```

### 分工

| 角色 | 负责内容 |
|------|---------|
| 队友 | 影石 X5 → RDK X5 → YOLO 检测 → 威胁评估 → WebSocket 推送 |
| 我 | 安卓中转 App → Rokid 眼镜 AR 显示 + 语音播报 |

---

## 通信协议（与方案B共用）

开发板 WebSocket Server（端口 8765）推送 JSON：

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

| 字段 | 类型 | 可选值 | 说明 |
|------|------|--------|------|
| type | string | `"alert"` | 消息类型 |
| severity | string | `low` / `medium` / `high` / `critical` | 威胁等级 |
| direction | string | `left_rear` / `right_rear` / `rear` / `left` / `right` | 来车方向 |
| distance | float | 0.0 ~ 12.0 | 距离（米） |
| speed | float | — | 接近速度（km/h） |
| object_type | string | `car` / `truck` / `motorcycle` / `bicycle` / `unknown` | 车辆类型 |
| timestamp | int | — | 毫秒时间戳 |

---

## 警报分级

| 等级 | 触发距离 | 眼镜背景色 | 音频反馈 |
|------|---------|-----------|---------|
| 低 (low) | ~10m | 深绿 `#FF004400` | 无 |
| 中 (medium) | ~6m | 橙色 `#FFFF8C00` | 单声 beep |
| 高 (high) | ~3m | 红色 `#FFFF0000` | TTS："注意 左后方来车，3米" |
| 紧急 (critical) | ~1m | 红色闪烁 | TTS："危险！左后方来车" |

安全状态：黑色背景 + 绿色 "✓ 安全"，3 秒无新警报自动恢复。

---

## 方向检测覆盖

影石 X5 360 全景摄像头覆盖 5 个方向：

```
          正前方（骑行方向）
              ↑
     左侧 ←  🚴  → 右侧
           ↙    ↘
      左后方    右后方
           ↓
         正后方
```

眼镜端方向文字映射：

| direction 字段 | 眼镜显示 |
|---------------|---------|
| left_rear | ⚠ 左后方来车 |
| right_rear | ⚠ 右后方来车 |
| rear | ⚠ 正后方来车 |
| left | ⚠ 左侧来车 |
| right | ⚠ 右侧来车 |

---

## 前置准备

### 1. Rokid 开发者注册（已完成）

- Rokid AR Platform: https://ar.rokid.com
- 应用名称: ridesafe
- appId: `f17b4b06ad474470a756b7efe746c06f`
- appSecret: 从后台获取
- 设备 SN: `1901092524001223`（已绑定）
- .lc 鉴权文件: 从后台「设备管理」→「下载鉴权文件」

### 2. Android Studio

- 下载: https://developer.android.com/studio
- 创建 Kotlin 项目，minSdk = 26（Android 8.0+）

### 3. 安卓手机

- 开启「开发者选项」→「USB 调试」
- 蓝牙和 WiFi 正常
- Android 8.0 以上
- USB 连电脑，Android Studio 直接安装（无需商店审核）

---

## 技术实现

### 技术栈

- **语言**: Kotlin
- **SDK**: Rokid CXR-M v1.0.4（手机端控制眼镜）
- **通信**: WebSocket（Java-WebSocket 1.5.6）+ BLE
- **JSON**: Gson 2.10.1
- **异步**: Kotlin Coroutines 1.7.3

### 依赖配置

**settings.gradle.kts:**
```kotlin
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
        maven { url = uri("https://maven.rokid.com/repository/maven-public/") }
    }
}
```

**build.gradle.kts (app):**
```kotlin
dependencies {
    implementation("com.rokid.cxr:client-m:1.0.4")
    implementation("org.java-websocket:Java-WebSocket:1.5.6")
    implementation("com.google.code.gson:gson:2.10.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
}
```

### App 模块结构

```
app/src/main/java/com/cyclingsafety/
├── MainActivity.kt           # 主界面：IP 输入、连接状态、启动/停止
├── service/
│   └── AlertService.kt       # Foreground Service 保持后台运行
├── connection/
│   ├── BoardWebSocket.kt     # WebSocket 客户端，接收开发板数据
│   └── GlassesManager.kt     # BLE 扫描 + CXR-M SDK 连接眼镜
├── alert/
│   ├── AlertProcessor.kt     # 警报逻辑：防抖/过滤/分级
│   └── GlassesRenderer.kt    # 眼镜 AR 显示（Custom View JSON）
├── model/
│   └── AlertData.kt          # 数据模型
└── util/
    └── AudioHelper.kt        # TTS 语音 + 音效管理
```

### 核心流程

```
1. 打开 App → 输入开发板 IP
2. 点击「连接眼镜」→ BLE 扫描（UUID: 00009100-...）→ 连接 Rokid Glasses
3. 点击「开始骑行」→ 连接开发板 WebSocket
4. 收到检测数据 → AlertProcessor 防抖/分级
5. → GlassesRenderer 更新眼镜 AR 显示
6. → AudioHelper 播放 TTS 语音
7. 循环 4-6 直到停止
```

---

## Rokid 眼镜交互细节

### BLE 连接

```kotlin
// BLE 扫描过滤
val ROKID_SERVICE_UUID = "00009100-0000-1000-8000-00805f9b34fb"

// 初始化蓝牙
CxrApi.getInstance().initBluetooth(activity, device, callback)
// → 回调返回 socketUuid + macAddress

// 建立授权连接
CxrApi.getInstance().connectBluetooth(
    context, socketUuid, macAddress, callback,
    snLcBytes,      // .lc 鉴权文件内容（byte[]）
    clientSecret    // appSecret 字符串
)
```

### AR 视觉显示（Custom View JSON）

初始化布局：
```kotlin
val layoutJson = """
{
  "type": "LinearLayout",
  "props": {
    "id": "root_layout",
    "layout_width": "match_parent",
    "layout_height": "match_parent",
    "orientation": "vertical",
    "gravity": "center",
    "backgroundColor": "#FF000000"
  },
  "children": [
    {
      "type": "TextView",
      "props": {
        "id": "direction_text",
        "text": "✓ 安全",
        "textColor": "#FF00FF00",
        "textSize": "20sp",
        "gravity": "center"
      }
    },
    {
      "type": "TextView",
      "props": {
        "id": "distance_text",
        "text": "",
        "textColor": "#FFFFFFFF",
        "textSize": "28sp",
        "gravity": "center",
        "paddingTop": "8dp"
      }
    }
  ]
}
"""
CxrApi.getInstance().openCustomView(layoutJson)
```

动态更新：
```kotlin
val updateJson = """
[
  {"action": "update", "id": "root_layout", "props": {"backgroundColor": "#FFFF0000"}},
  {"action": "update", "id": "direction_text", "props": {"text": "⚠ 左后方来车", "textColor": "#FFFFFFFF"}},
  {"action": "update", "id": "distance_text", "props": {"text": "3.0m"}}
]
"""
CxrApi.getInstance().updateCustomView(updateJson)
```

### TTS 语音播报

```kotlin
// 语音播报到眼镜扬声器
CxrApi.getInstance().sendGlobalTtsContent("注意，左后方来车，距离3米")

// 紧急时加快语速
CxrApi.getInstance().setLocalTtsSpeed(1.5f)
CxrApi.getInstance().sendGlobalTtsContent("危险！左后方！")

// 将手机音频路由到眼镜（播放自定义音效时）
CxrApi.getInstance().setCommunicationDevice()
// ... 播放音效 ...
CxrApi.getInstance().clearCommunicationDevice()
```

### 警报处理逻辑

```
收到检测数据
  │
  ├── 过滤：distance > 12m → 忽略
  ├── 防抖：同方向 500ms 内不重复触发视觉更新
  │         同方向 3s 内不重复触发 TTS
  ├── 分级：
  │    distance > 10m  → low（深绿，无音频）
  │    distance > 6m   → medium（橙色 + 单声beep）
  │    distance > 3m   → high（红色 + TTS语音）
  │    distance <= 3m  → critical（红色闪烁 + 紧急语音）
  │
  └── 恢复：3秒无新警报 → 回到安全状态
```

---

## Rokid Glasses 能力

| 反馈方式 | 支持 | 说明 |
|---------|------|------|
| AR 视觉叠加 | ✅ | Custom View JSON，支持文字/颜色/动态更新 |
| TTS 语音播报 | ✅ | `sendGlobalTtsContent()` 到眼镜扬声器 |
| 自定义音效 | ✅ | 通过 `setCommunicationDevice()` 路由 |
| 振动/触觉 | ❌ | 硬件不支持 |
| 触摸/点击 | ❌ | `supportsTapEvents = false` |

---

## 开发步骤

| 步骤 | 内容 | 状态 |
|------|------|------|
| 1 | Rokid 开发者注册 + 创建应用 | ✅ 已完成 |
| 2 | 绑定设备 SN | ✅ 已完成 |
| 3 | 下载 .lc 鉴权文件 | ⏳ Rokid 服务器 503，等待恢复 |
| 4 | 安装 Android Studio + 搭建项目 | 待开始 |
| 5 | 接入 CXR-M SDK + BLE 连接眼镜 | 待开始 |
| 6 | 眼镜显示 Hello World 测试 | 待开始 |
| 7 | WebSocket 客户端 + 模拟数据测试 | 待开始 |
| 8 | HUD 显示 + TTS 音频 + 分级逻辑 | 待开始 |
| 9 | 与开发板联调 | 待开始 |
| 10 | 骑行实测 + 调优 | 待开始 |

---

## 联调方式

与方案B 相同的 WiFi 连接方式：

```
开发板 ──WiFi──▸ 安卓手机 App ──BLE──▸ Rokid Glasses
         │
    同一个 WiFi 网络
    （手机开热点，板子连热点）
```

队友的板子需要运行 WebSocket Server（端口 8765），推送约定格式的 JSON 数据。

---

## 风险与备份

| 风险 | 影响 | 应对 |
|------|------|------|
| Rokid .lc 文件下载服务 503 | 无法连接眼镜 | 等恢复，或联系 Rokid 客服 |
| CXR-M SDK 连接不稳定 | 眼镜断开 | SDK 内置重连机制 |
| BLE 延迟过高 | 警报不及时 | 目标 <200ms，实测验证 |
| 方案A 完全受阻 | 无法使用眼镜 | 切换到方案B（手机 HUD，已完成） |

方案B 作为完整备份已实现并可运行，见 [README.md](README.md)。
