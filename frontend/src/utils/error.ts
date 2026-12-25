/**
 * 统一错误信息提取工具
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 前端调用接口失败时，axios 会抛出 AxiosError，不同失败场景结构不一样：
 *
 *  1. 后端主动拒绝（400/401/403/404）→ response.data.detail 是一句中文提示
 *     （FastAPI 的 HTTPException(status_code=400, detail="已存在同名父主题")）
 *  2. 参数校验失败（422）→ response.data.detail 是一个数组 [{ msg: "..." }]
 *  3. 后端崩了（500）→ response.data.detail 是异常信息字符串
 *  4. 根本连不上后端（后端没启动 / 网络断了）→ 没有 response，code 为 ERR_NETWORK
 *
 * 之前的写法 `e?.response?.data?.detail || '创建失败，请重试'` 在 2/4 两种情况下
 * 拿不到可读文本，只能显示笼统的「创建失败，请重试」，很难排查。
 * 这里统一处理，让用户每次都能看到真正的原因。
 */
import axios from 'axios'

export function getErrorMessage(e: unknown, fallback = '操作失败，请重试'): string {
  // 先把原始错误打到控制台，方便打开 F12 排查
  console.error('[API 请求失败]', e)

  if (axios.isAxiosError(e)) {
    const data = e.response?.data as any
    const detail = data?.detail

    // 情况 1 / 3：detail 是字符串
    if (typeof detail === 'string' && detail.trim()) return detail

    // 情况 2：FastAPI 422 校验错误，detail 是数组
    if (Array.isArray(detail) && detail.length > 0) {
      return detail
        .map((item: any) => item?.msg || JSON.stringify(item))
        .join('；')
    }

    // 情况 4：没有拿到任何响应 —— 后端没启动或网络不通
    if (!e.response || e.code === 'ERR_NETWORK') {
      return '无法连接后端服务，请确认后端已启动（http://localhost:8000）后重试'
    }

    // 其他有响应但没 detail 的情况（比如代理返回空 500）
    return `${fallback}（HTTP ${e.response.status}）`
  }

  if (e instanceof Error && e.message) {
    return `${fallback}（${e.message}）`
  }

  return fallback
}
