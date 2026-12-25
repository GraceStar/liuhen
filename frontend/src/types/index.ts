/**
 * 核心类型定义 — 整个前端共享的数据结构
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * TypeScript 的 interface 类似 Kotlin 的 data class，
 * 用于定义对象的"形状"（有哪些字段、什么类型）。
 * 好处是编译时就能发现拼写错误和类型不匹配。
 */

/**
 * 父主题类型：
 *   'work' / 'study' / 'observe' = 系统预置三大类
 *   'custom' = 用户自定义的父主题（type 统一记为 custom）
 */
export type CategoryType = string

/** 父主题（分类） */
export interface Category {
  id: number
  name: string
  type: CategoryType
  icon: string
  sortOrder: number
  isCustom?: boolean   // true = 用户自定义的父主题（可改名/删除）
  createdAt: string
}

export interface Topic {
  id: number
  name: string
  description: string
  categoryId: number
  categoryType: CategoryType
  categoryName?: string | null   // 所属父主题名称（后端返回）
  categoryIcon?: string | null   // 所属父主题图标（后端返回）
  isDefault: boolean
  color: string
  createdAt: string
  updatedAt: string
}

/** 任务的三态 — 看板的核心流转 */
export type TaskStatus = 'todo' | 'doing' | 'done'

export interface Task {
  id: number
  title: string
  description: string
  status: TaskStatus
  importance: number  // 1 ~ 5 星
  topicId: number
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

/** 成果统计数据（对应后端 /tasks/achievements 接口） */
export interface AchievementSummary {
  totalDone: number
  avgImportance: number
  doneByMonth: Record<string, number>
  highImportanceTasks: Task[]
  recentDone: Task[]
}

/** AI 复盘分析结果 */
export interface AIAnalysisResult {
  topicName: string
  analysis: string
  suggestions: string
  generatedAt: string
}

/** 年终工作总结（PPT 友好格式） */
export interface AnnualSummary {
  title: string
  outline: string        // Markdown 大纲
  keyNumbers: string      // 关键数据
  chartSuggestions: string // 图表建议
  pptContent: string      // PPT 可用图文
}

/** 主题色模式 */
export type ThemeMode = 'light' | 'dark' | 'system'

// ──────────────────────────────────────────────
// 认证相关类型（新增）
// ──────────────────────────────────────────────

/** 登录用户信息（从后端 /auth/me 接口返回） */
export interface User {
  id: number
  username: string
  createdAt: string | null
}

/** 登录/注册返回结果 */
export interface AuthResult {
  token: string    // JWT 令牌，后续所有 API 调用都要带上
  user: User       // 用户基本信息
}

// ──────────────────────────────────────────────
// 每日待办相关类型（新增）
// ──────────────────────────────────────────────

/** 每日待办的分区 — 个人区 / 工作区 */
export type DailyZone = 'personal' | 'work'

/** 每日待办事项 */
export interface DailyTodo {
  id: number
  zone: DailyZone
  title: string
  todoDate: string      // 当前归属日期 YYYY-MM-DD
  startDate: string     // 最早创建日期（用于「开始于 xx/xx」标注）
  done: boolean
  doneAt: string | null // 完成时间
  createdAt: string
  updatedAt: string
}

/** 某天待办汇总（总览入口 + 日历点选查看） */
export interface DailySummary {
  date: string
  total: number
  done: number
  personalTotal: number
  personalDone: number
  workTotal: number
  workDone: number
  pending: number
}

/** 日历月度统计：日期 -> 完成情况 */
export interface CalendarDayStat {
  done: number
  pending: number
  total: number
}
