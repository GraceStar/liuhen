/**
 * 日期工具函数 — 每日待办页和日历页共用
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 统一处理 YYYY-MM-DD 格式的日期字符串，避免各处重复写 Date 逻辑。
 */

/** 返回中国时区今天的日期字符串 YYYY-MM-DD */
export function todayStr(): string {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

/** 把 YYYY-MM-DD 解析为本地 Date 对象（避免 new Date('YYYY-MM-DD') 的 UTC 时区坑） */
export function parseDate(str: string): Date {
  const [y, m, d] = str.split('-').map(Number)
  return new Date(y, m - 1, d)
}

/** 日期字符串加/减 N 天，返回新的 YYYY-MM-DD */
export function addDays(dateStr: string, days: number): string {
  const d = parseDate(dateStr)
  d.setDate(d.getDate() + days)
  return formatDate(d)
}

/** Date 对象转 YYYY-MM-DD */
export function formatDate(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

/** 中文格式化：12月25日 · 周四 */
const WEEK_NAMES = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

export function formatChinese(dateStr: string): string {
  const d = parseDate(dateStr)
  return `${d.getMonth() + 1}月${d.getDate()}日 · ${WEEK_NAMES[d.getDay()]}`
}

/** 短格式：12/25（用于「开始于」标注） */
export function formatShort(dateStr: string): string {
  const d = parseDate(dateStr)
  return `${d.getMonth() + 1}/${d.getDate()}`
}

/** 判断是否今天 */
export function isToday(dateStr: string): boolean {
  return dateStr === todayStr()
}

/** 获取某年某月的天数 */
export function daysInMonth(year: number, month: number): number {
  return new Date(year, month, 0).getDate()
}

/** 获取某年某月第一天是星期几（周一=1 ... 周日=7） */
export function firstWeekday(year: number, month: number): number {
  const d = new Date(year, month - 1, 1)
  const w = d.getDay() // 0=周日
  return w === 0 ? 7 : w
}
