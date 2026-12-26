/* cocot 코코트(코스트코·트레이더스 할인) 서비스워커
 * - 셸 자산(./, index.html, manifest.json, privacy.html, 아이콘)은 캐시에서 바로
 * - deals.json(할인 데이터)은 network-first: 온라인이면 항상 최신, 오프라인일 때만 캐시 fallback
 * - 캐시 버전 cocot-v3(중앙 로고·트레이더스 그린·3사 상징색 리뉴얼), 버전이 바뀌면 이전 cocot-* 캐시 정리
 */
var VERSION = 'cocot-v3';
var SHELL_CACHE = VERSION + '-shell';
var DATA_CACHE = VERSION + '-data';

var SHELL_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './privacy.html',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/maskable-512.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then(function (cache) {
        // addAll은 한 파일이라도 실패하면 통째로 실패하므로 개별 add로 담는다
        return Promise.all(SHELL_ASSETS.map(function (url) {
          return cache.add(new Request(url, { cache: 'reload' })).catch(function () {});
        }));
      })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.map(function (key) {
          if (key.indexOf('cocot-') === 0 && key !== SHELL_CACHE && key !== DATA_CACHE) {
            return caches.delete(key);
          }
          return null;
        }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

/* network-first: 온라인이면 네트워크 응답을 받아 캐시에 갱신하고, 실패(오프라인)하면 캐시 fallback */
function networkFirst(request, cacheName, fallbackUrl) {
  return fetch(request).then(function (res) {
    if (res && res.ok) {
      var copy = res.clone();
      caches.open(cacheName).then(function (cache) { cache.put(request, copy); }).catch(function () {});
    }
    return res;
  }).catch(function () {
    return caches.match(request).then(function (hit) {
      if (hit) return hit;
      if (fallbackUrl) return caches.match(fallbackUrl);
      return new Response('오프라인 상태예요. 연결 후 다시 열어 주세요.', {
        status: 503,
        headers: { 'Content-Type': 'text/plain; charset=utf-8' }
      });
    });
  });
}

/* stale-while-revalidate: 캐시를 바로 주고, 뒤에서 최신본으로 갱신 */
function staleWhileRevalidate(request, cacheName) {
  return caches.open(cacheName).then(function (cache) {
    return cache.match(request).then(function (cached) {
      var network = fetch(request).then(function (res) {
        if (res && res.ok) cache.put(request, res.clone());
        return res;
      }).catch(function () { return null; });
      if (cached) {
        network.catch(function () {});
        return cached;
      }
      return network.then(function (res) {
        if (res) return res;
        return new Response('오프라인 상태예요. 연결 후 다시 열어 주세요.', {
          status: 503,
          headers: { 'Content-Type': 'text/plain; charset=utf-8' }
        });
      });
    });
  });
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  // 같은 출처(pepboy1.github.io/smart-tools/coco-cart/)만 다룬다.
  // 다른 출처(글꼴 CDN, 쿠팡 위젯, 방문자 카운터 등)는 브라우저 기본 동작에 맡긴다.
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf(new URL(self.registration.scope).pathname) !== 0) return;

  // 할인 데이터: network-first (온라인이면 항상 최신)
  if (/\/deals\.json$/.test(url.pathname)) {
    event.respondWith(networkFirst(req, DATA_CACHE));
    return;
  }

  // 페이지 이동(HTML): network-first, 오프라인이면 캐시된 셸
  if (req.mode === 'navigate') {
    event.respondWith(networkFirst(req, SHELL_CACHE, './index.html'));
    return;
  }

  // 그 밖의 셸 자산(아이콘·manifest·privacy 등): 캐시 우선 + 뒤에서 갱신
  event.respondWith(staleWhileRevalidate(req, SHELL_CACHE));
});
