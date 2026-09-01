// Minimal service worker -- kun her for aa gjore appen installerbar
// (PWA-krav paa noen plattformer). Den cacher ingenting og griper
// bevisst IKKE inn i noen foresporsler (ingen respondWith) -- chat,
// oversettelse og lyd skal alltid ga rett til nettverket som normalt.
//
// Tidligere hadde denne en fetch-handler som kalte
// event.respondWith(fetch(event.request)) for "gjennomsiktighet",
// men over selvsignert HTTPS kunne det interne fetch-kallet i
// service worker-en feile paa en maate som blokkerte sidelasting
// helt paa Safari/iOS ("FetchEvent.respondWith received an error").
// Uten respondWith haandterer nettleseren foresporsler helt normalt,
// service workeren staar bare passivt og observerer.
self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  self.clients.claim();
});

self.addEventListener('fetch', () => {});
