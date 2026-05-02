# 方案A：安卓手机 + Rokid 眼镜（AR 警报）

## 概述

借一台安卓手机作为中转层，通过 Rokid CXR-M SDK 连接 Rokid Glasses，在骑行中通过 AR 视觉叠加和语音播报实现实时安全警报。

## 系统架构

```
RDK X5 开发板              安卓手机                 Rokid Glasses
┌──────────────┐   WiFi   ┌───────────────┐   BLE   ┌──────────────┐
│ 影石X5 摄像头 │         │               │         │              │
│              │         │  中转 App      │         │  AR 视觉警报  │
│ YOLO 检测    │──WS──▸ │  ·WS 客户端   │──────▸ │  ·方向指示    │
│ 威胁评估     │         │  ·CXR-M SDK   │         │  ·颜色分级    │
│ GPS 记录     │         │  ·警报逻辑    │         │  ·距离显示    │
│              │         │               │   BT    │              │
│ WS Server    │         │               │──────▸ │  音频警报     │
│ :8765        │         │               │         │  ·TTS 语音   │
└──────────────┘         └───────────────┘         └──────────────┘
```

## 前置准备

### 1. 注册 Rokid 开发者（最重要！先做这步）
- 访问 https://ar.rokid.com 注册开发者账号
- 创建应用，获取 `clientSecret`
- 绑定 Rokid Glasses 的 SN 号，下载 SN 授权文件（`.lc`）
- **没有这两个凭证，SDK 无法连接眼镜，后续全部无法进行**

### 2. 安装 Android Studio
- 下载：https://developer.android.com/studio
- 创建 Kotlin 项目，minSdk = 26（Android 8.0+）

### 3. 准备安卓手机
- 开启「开发者选项」→「USB 调试」
- 确认蓝牙和 WiFi 正常
- Android 8.0 以上
- 通过 USB 连接电脑，Android Studio 直接安装 App（无需商店审核）

## 通信协议（与队友约定）

开发板 WebSocket Server（端口 8765）推送的 JSON 格式：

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

| 字段 | 可选值 | 说明 |
|------|--------|------|
| severity | `safe` / `low` / `medium` / `high` / `critical` | 威胁等级 |
| direction | `left_rear` / `right_rear` / `rear` / `left` / `right` | 来车方向 |
| distance | 浮点数 | 距离（米） |
| speed | 浮点数 | 接近速度（km/h） |
| object_type | `car` / `truck` / `motorcycle` / `bicycle` / `unknown` | 物体类型 |

## Android App 技术实现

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
    // Rokid CXR-M SDK
    implementation("com.rokid.cxr:client-m:1.0.4")
    // WebSocket
    implementation("org.java-websocket:Java-WebSocket:1.5.6")
    // JSON
    implementation("com.google.code.gson:gson:2.10.1")
    // Coroutines
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
}
```

### 项目结构

```
app/src/main/java/com/cyclingsafety/
├── MainActivity.kt           # 主界面：连接状态、IP设置、启动/停止
├── service/
│   └── AlertService.kt       # Foreground Service 保持后台运行
├── connection/
│   ├── BoardWebSocket.kt     # WebSocket 客户端，连接开发板
│   └── GlassesManager.kt    # CXR-M SDK，管理眼镜 BLE 连接
├── alert/
│   ├── AlertProcessor.kt     # 警报逻辑：防抖、过滤、分级
│   └── GlassesRenderer.kt   # 眼镜 AR 显示渲染
├── model/
│   └── AlertData.kt          # 数据模型
└── util/
    └── AudioHelper.kt        # TTS 和音效管理
```

### 核心流程

```
1. 打开 App → 输入开发板 IP 地址
2. 点击「连接眼镜」→ BLE 扫描 → 连接 Rokid Glasses
3. 点击「开始骑行」→ 连接开发板 WebSocket
4. 收到检测数据 → AlertProcessor 处理（防抖/分级）
5. → GlassesRenderer 更新眼镜 AR 显示
6. → AudioHelper 播放 TTS 语音
7. 循环 4-6 直到停止
```

### Rokid 眼镜连接流程（基于 CXR-M SDK）

```kotlin
// 1. BLE 扫描 Rokid Glasses
// 服务 UUID: "00009100-0000-1000-8000-00805f9b34fb"
val scanFilter = ScanFilter.Builder()
    .setServiceUuid(ParcelUuid.fromString("00009100-0000-1000-8000-00805f9b34fb"))
    .build()

// 2. 初始化蓝牙连接
CxrApi.getInstance().initBluetooth(activity, device, callback)
// → 回调返回 socketUuid + macAddress

// 3. 建立连接（需要授权凭证）
CxrApi.getInstance().connectBluetooth(
    context, socketUuid, macAddress, callback,
    snLcBytes,      // SN 授权文件内容
    clientSecret    // 开发者密钥
)

// 4. 初始化 WiFi P2P（用于文件同步，可选）
CxrApi.getInstance().initWifiP2P(callback)
```

### AR 显示设计

使用 CXR-M 的 Custom View 系统（JSON 布局 → 渲染到眼镜）。

#### 初始化布局（openCustomView）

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
        "layout_width": "match_parent",
        "layout_height": "wrap_content",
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
        "layout_width": "match_parent",
        "layout_height": "wrap_content",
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

#### 更新显示（updateCustomView）

```kotlin
// 收到 "左后方来车, 3.2m, 高威胁" 时：
val updateJson = """
[
  {"action": "update", "id": "root_layout", "props": {"backgroundColor": "#FFFF0000"}},
  {"action": "update", "id": "direction_text", "props": {"text": "⚠ 左后方来车", "textColor": "#FFFFFFFF"}},
  {"action": "update", "id": "distance_text", "props": {"text": "3.2m"}}
]
"""
CxrApi.getInstance().updateCustomView(updateJson)
```

#### 颜色分级

| 威胁等级 | 背景色 | 含义 |
|---------|--------|------|
| safe | `#FF000000`（黑色） | 无威胁，最小化显示 |
| low | `#FF004400`（深绿） | 远距离检测到车辆 >10m |
| medium | `#FFFF8C00`（橙色） | 中距离 5-10m，注意 |
| high | `#FFFF0000`（红色） | 近距离 <5m，危险！ |
| critical | `#FFFF0000` 闪烁 | 极近 <2m，紧急！ |

#### 方向文字映射

| direction | 显示文字 |
|-----------|---------|
| left_rear | ⚠ 左后方来车 |
| right_rear | ⚠ 右后方来车 |
| rear | ⚠ 正后方来车 |
| left | ⚠ 左侧来车 |
| right | ⚠ 右侧来车 |

### 音频警报

```kotlin
// TTS 语音播报（眼镜扬声器）
CxrApi.getInstance().sendGlobalTtsContent("注意，左后方来车，距离3米")

// 紧急短促播报
CxrApi.getInstance().setLocalTtsSpeed(1.5f)  // 加快语速
CxrApi.getInstance().sendGlobalTtsContent("危险！左后方！")

// 音频路由到眼镜（播放自定义音效时使用）
CxrApi.getInstance().setCommunicationDevice()
// ... 播放音效 ...
CxrApi.getInstance().clearCommunicationDevice()
```

### 警报逻辑（AlertProcessor）

```
收到检测数据
  │
  ├── 过滤：distance > 15m → 忽略
  ├── 防抖：同方向 500ms 内不重复触发视觉更新
  │         同方向 3s 内不重复触发 TTS
  ├── 分级：
  │    distance > 10m        → low（绿色，无音频）
  │    distance 5-10m        → medium（橙色 + 单次beep）
  │    distance 2-5m         → high（红色 + TTS语音）
  │    distance < 2m         → critical（红闪 + 紧急语音）
  │
  └── 恢复：3秒无新警报 → 回到安全状态（绿色/黑色）
```

## Rokid 眼镜能力确认

| 反馈方式 | 支持？ | 说明 |
|---------|--------|------|
| AR 视觉叠加 | ✅ | Custom View JSON 布局，支持文字/颜色/动态更新 |
| TTS 语音播报 | ✅ | `sendGlobalTtsContent()` |
| 原始音频播放 | ✅ | 通过 `setCommunicationDevice()` 路由 |
| 震动/触觉 | ❌ | 不支持 |
| 触摸/点击 | ❌ | `supportsTapEvents = false` |

## 开发步骤

| 步骤 | 内容 | 预计时间 |
|------|------|---------|
| 1 | Rokid 开发者注册 + 获取凭证 | 1-2天（等审核） |
| 2 | Android 项目搭建 + SDK 接入 | 2小时 |
| 3 | BLE 扫描连接 Rokid Glasses | 3小时 |
| 4 | 眼镜显示 Hello World 测试 | 1小时 |
| 5 | WebSocket 客户端（模拟数据测试） | 2小时 |
| 6 | HUD 显示逻辑 + TTS 音频 | 3小时 |
| 7 | 与开发板联调 | 2小时 |
| 8 | 骑行实测 + 调优 | 持续 |

## 风险与备份

- **风险**：Rokid 开发者审核慢，拿不到 clientSecret 和 .lc 文件
- **备份**：立即切换到方案B（iPhone Web App），已完整设计好
