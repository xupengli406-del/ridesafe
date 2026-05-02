const CACHE_NAME = 'cycling-hud-v1';
const ASSETS = [
    '/',
    '/index.html',
    '/css/hud.css',
    '/js/wakelock.js',
    '/js/websocket.js',
    '/js/hud.js',
    '/js/audio.js',
    '/js/app.js',
    '/manifest.json'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
    );
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
        )
    );
    self.clients.claim();
});

self.addEventListener('fetch', (event) => {
    if (event.request.url.includes('ws://')) return;
    event.respondWith(
        fetch(event.request).catch(() => caches.match(event.request))
    );
});
