let ws = null;
let audio = null;
let lastAlertTime = 0;
let clearTimer = null;

const DEBOUNCE_MS = 500;
const CLEAR_DELAY_MS = 3000;
const MAX_DISTANCE = 12;

const IP_STORAGE_KEY = 'cycling-hud-ip';

window.addEventListener('DOMContentLoaded', () => {
    const saved = localStorage.getItem(IP_STORAGE_KEY);
    if (saved) document.getElementById('ip-input').value = saved;

    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(() => {});
    }
});

async function startRide() {
    const ipInput = document.getElementById('ip-input');
    const boardIP = ipInput.value.trim();
    if (!boardIP) { ipInput.focus(); return; }

    localStorage.setItem(IP_STORAGE_KEY, boardIP);

    audio = new AlertAudio();
    audio.init();

    await requestWakeLock();

    if (document.documentElement.requestFullscreen) {
        document.documentElement.requestFullscreen().catch(() => {});
    } else if (document.documentElement.webkitRequestFullscreen) {
        document.documentElement.webkitRequestFullscreen();
    }

    ws = new AlertWebSocket(boardIP);
    ws.onAlert = handleAlert;
    ws.onStatusChange = (status) => {
        updateConnectionStatus('hud-status', status);
        updateConnectionStatus('setup-status', status);
    };
    ws.connect();

    document.getElementById('setup').style.display = 'none';
    document.getElementById('hud-container').style.display = 'flex';
    resetEventCount();
    clearHUD();
}

function handleAlert(data) {
    const now = Date.now();
    if (now - lastAlertTime < DEBOUNCE_MS) return;
    if (data.distance > MAX_DISTANCE) return;

    lastAlertTime = now;

    updateHUD(data);
    audio.playAlert(data.severity);

    if (data.severity === 'high' || data.severity === 'critical') {
        const dirText = (DIRECTION_TEXT[data.direction] || '').trim();
        const dist = data.distance.toFixed(0);
        if (data.severity === 'critical') {
            audio.speak('危险！' + dirText);
        } else {
            audio.speak('注意' + dirText + '，' + dist + '米');
        }
    }

    clearTimeout(clearTimer);
    clearTimer = setTimeout(clearHUD, CLEAR_DELAY_MS);
}

function stopRide() {
    if (ws) { ws.disconnect(); ws = null; }
    clearTimeout(clearTimer);
    releaseWakeLock();

    if (document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
    } else if (document.webkitExitFullscreen) {
        document.webkitExitFullscreen();
    }

    document.getElementById('hud-container').style.display = 'none';
    document.getElementById('setup').style.display = 'flex';
}

function updateConnectionStatus(elementId, status) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.className = 'status-text';
    switch (status) {
        case 'connected':
            el.textContent = '已连接';
            el.classList.add('connected');
            break;
        case 'connecting':
            el.textContent = '连接中...';
            el.classList.add('connecting');
            break;
        default:
            el.textContent = '重连中...';
            el.classList.add('error');
    }
}

// ===== 演示模式 =====

function showDemoPanel() {
    if (!audio) {
        audio = new AlertAudio();
        audio.init();
    }
    document.getElementById('setup').style.display = 'none';
    document.getElementById('demo-mode').style.display = 'flex';
    demoClearHUD();
}

function hideDemoPanel() {
    document.getElementById('demo-mode').style.display = 'none';
    document.getElementById('setup').style.display = 'flex';
}

function demoAlert(severity, direction, distance, objectType) {
    const colors = SEVERITY_COLORS[severity] || SEVERITY_COLORS.medium;
    const hud = document.getElementById('demo-hud');
    const arrowEl = document.getElementById('demo-arrow');
    const dirEl = document.getElementById('demo-direction');
    const distEl = document.getElementById('demo-distance');
    const objEl = document.getElementById('demo-object-type');

    hud.style.backgroundColor = colors.bg;

    arrowEl.textContent = DIRECTION_ARROW[direction] || '';
    arrowEl.style.color = colors.text;

    dirEl.textContent = DIRECTION_TEXT[direction] || direction;
    dirEl.style.color = colors.text;

    distEl.textContent = distance.toFixed(1) + 'm';
    distEl.style.color = colors.text;

    objEl.textContent = OBJECT_TYPE_TEXT[objectType || 'car'] || '';

    if (severity === 'critical') {
        hud.classList.add('flash');
    } else {
        hud.classList.remove('flash');
    }

    dirEl.classList.remove('pulse');
    void dirEl.offsetWidth;
    dirEl.classList.add('pulse');

    if (audio) {
        audio.playAlert(severity);
        if (severity === 'high' || severity === 'critical') {
            const dirText = (DIRECTION_TEXT[direction] || '').trim();
            if (severity === 'critical') {
                audio.speak('危险！' + dirText);
            } else {
                audio.speak('注意' + dirText + '，' + Math.round(distance) + '米');
            }
        }
    }

    clearTimeout(clearTimer);
    clearTimer = setTimeout(demoClearHUD, CLEAR_DELAY_MS);
}

function demoClearHUD() {
    const hud = document.getElementById('demo-hud');
    hud.style.backgroundColor = '#000000';
    hud.classList.remove('flash');
    document.getElementById('demo-arrow').textContent = '';
    document.getElementById('demo-direction').textContent = '安全';
    document.getElementById('demo-direction').style.color = '#00cc66';
    document.getElementById('demo-distance').textContent = '';
    document.getElementById('demo-object-type').textContent = '';
}

function demoSequence() {
    const steps = [
        { severity: 'low',      direction: 'rear',       distance: 10,  object_type: 'car' },
        { severity: 'medium',   direction: 'left_rear',  distance: 6,   object_type: 'car' },
        { severity: 'high',     direction: 'left_rear',  distance: 3,   object_type: 'car' },
        { severity: 'critical', direction: 'left_rear',  distance: 1,   object_type: 'car' },
        { severity: 'safe' }
    ];

    steps.forEach((step, i) => {
        setTimeout(() => {
            if (step.severity === 'safe') {
                demoClearHUD();
            } else {
                demoAlert(step.severity, step.direction, step.distance, step.object_type);
            }
        }, i * 2000);
    });
}
