// Minimal service worker -- kun her for aa gjore appen installerbar
// (PWA-krav). Den cacher ingenting og lar alle foresporsler ga rett
// til nettverket, siden chat/oversettelse/lyd uansett trenger nett.
self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  event.respondWith(fetch(event.request));
});
