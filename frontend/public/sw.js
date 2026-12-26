/**
 * 留痕 · Service Worker（PWA 离线缓存 + 可安装）
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 它跑在浏览器后台，负责两件事：
 *   1. 把页面的静态资源提前缓存起来 → 没网/弱网时也能打开骨架
 *   2. 监听 fetch 请求 → 静态资源走缓存，接口（/api）永远走网络
 *
 * 缓存策略（简单够用）：
 *   - /api/*            → 不缓存，直接走网络（数据必须实时且要带登录态）
 *   - 页面导航（HTML）   → 网络优先，失败时回退到缓存的 index.html
 *   - 其他同源静态资源   → 缓存优先，缓存没用过再去网络并把结果存起来
 *
 * 注意：改了这里或静态资源后，把 VERSION 加 1 可让旧缓存自动清理。
 */
const VERSION = 'liuhen-v1'
const STATIC_CACHE = `${VERSION}-static`
const CORE_ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './favicon.svg',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
]

// 安装：预先缓存核心文件
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) => cache.addAll(CORE_ASSETS)).then(() => self.skipWaiting())
  )
})

// 激活：清理旧版本缓存并立即接管页面
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  )
})

self.addEventListener('fetch', (event) => {
  const req = event.request
  if (req.method !== 'GET') return

  const url = new URL(req.url)
  // 只处理同源请求；接口请求直接放行，不缓存
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  // 页面导航：网络优先，断网时回退到缓存的应用壳
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone()
          caches.open(STATIC_CACHE).then((cache) => cache.put('./index.html', copy))
          return res
        })
        .catch(() => caches.match('./index.html'))
    )
    return
  }

  // 静态资源：缓存优先，命中直接返回，否则请求网络并缓存
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached
      return fetch(req).then((res) => {
        // 只缓存正常的同源响应（跳过 opaque / 错误响应）
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone()
          caches.open(STATIC_CACHE).then((cache) => cache.put(req, copy))
        }
        return res
      })
    })
  )
})
