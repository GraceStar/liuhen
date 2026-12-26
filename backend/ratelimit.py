"""
内存限流器 — 防止注册 / 登录 / AI 接口被脚本刷
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
原理：滑动窗口。记录每个 key（IP 或 用户ID）最近 window_seconds 秒内的请求时间戳，
      数量达到 limit 就直接返回 429（Too Many Requests）。

类比 Android：类似用时间戳队列做的点击防抖/节流阀，只不过这里是服务端按 IP 限。

注意：
  - 计数存在进程内存里，重启清零；uvicorn 开 2 个 worker 时每个 worker 各算一份，
    实际阈值约为设定的 2 倍，对「挡脚本」这个目标足够。
  - 只用于单机小站点，不需要 Redis。
"""
import time
from threading import Lock
from fastapi import HTTPException, Request


class SlidingWindowLimiter:
    def __init__(self):
        # (scope, key) -> [时间戳, ...]
        self._hits: dict[tuple[str, str], list[float]] = {}
        self._lock = Lock()

    def check(self, scope: str, key: str, limit: int, window_seconds: int) -> None:
        """超过 limit 次 / window_seconds 秒则抛 429；否则记一次。"""
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            # 键太多时清理过期记录，防止内存无限增长
            if len(self._hits) > 10000:
                cleaned = {}
                for k, v in self._hits.items():
                    alive = [t for t in v if t > cutoff]
                    if alive:
                        cleaned[k] = alive
                self._hits = cleaned

            k = (scope, key)
            timestamps = [t for t in self._hits.get(k, []) if t > cutoff]
            if len(timestamps) >= limit:
                retry = max(1, int(timestamps[0] + window_seconds - now) + 1)
                self._hits[k] = timestamps
                raise HTTPException(
                    status_code=429,
                    detail=f"操作过于频繁，请 {retry} 秒后再试",
                    headers={"Retry-After": str(retry)},
                )
            timestamps.append(now)
            self._hits[k] = timestamps


limiter = SlidingWindowLimiter()


def client_ip(request: Request) -> str:
    """
    取客户端真实 IP。
    经 Nginx 反代后 request.client.host 永远是 127.0.0.1，
    所以优先读 Nginx 写入的 X-Real-IP（由 $remote_addr 覆盖，客户端伪造无效）。
    """
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"
