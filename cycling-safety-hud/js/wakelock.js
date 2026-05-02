let wakeLock = null;

async function requestWakeLock() {
    if (!('wakeLock' in navigator)) {
        console.warn('Wake Lock API 不支持');
        return false;
    }
    try {
        wakeLock = await navigator.wakeLock.request('screen');
        wakeLock.addEventListener('release', () => { wakeLock = null; });
        document.addEventListener('visibilitychange', onVisibilityChange);
        return true;
    } catch (err) {
        console.error('Wake Lock 失败:', err);
        return false;
    }
}

async function onVisibilityChange() {
    if (document.visibilityState === 'visible' && wakeLock === null) {
        try {
            wakeLock = await navigator.wakeLock.request('screen');
        } catch (e) {}
    }
}

function releaseWakeLock() {
    if (wakeLock) {
        wakeLock.release();
        wakeLock = null;
    }
    document.removeEventListener('visibilitychange', onVisibilityChange);
}
