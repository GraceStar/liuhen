<script setup lang="ts">
/**
 * 日历页 — 按月查看每日待办完成情况
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 功能：
 *  - 切换年份 / 月份
 *  - 每天用圆点标记完成情况（绿点=全完成，黄点=有遗留）
 *  - 点击某天查看当天个人区/工作区的完成详情
 *  - 可跳转到该天的每日待办页继续编辑
 */
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getCalendarStats, getDailySummary } from '@/api'
import type { CalendarDayStat, DailySummary } from '@/types'
import {
  todayStr, daysInMonth, firstWeekday, formatChinese, isToday,
} from '@/composables/useDate'
import { ChevronLeft, ChevronRight, Loader2, ArrowRight } from '@lucide/vue'

const router = useRouter()

// 当前显示的年份 / 月份（默认今天所在年月）
const now = new Date()
const year = ref(now.getFullYear())
const month = ref(now.getMonth() + 1)  // 1-12

// 月度统计：{ "YYYY-MM-DD": {done, pending, total} }
const monthStats = ref<Record<string, CalendarDayStat>>({})
const loading = ref(false)

// 选中的某天（默认今天）
const selectedDate = ref(todayStr())
const selectedSummary = ref<DailySummary | null>(null)
const summaryLoading = ref(false)

// ─── 月份切换 ───
function prevMonth() {
  if (month.value === 1) { month.value = 12; year.value-- }
  else month.value--
  loadMonth()
}
function nextMonth() {
  if (month.value === 12) { month.value = 1; year.value++ }
  else month.value++
  loadMonth()
}
function goToday() {
  year.value = now.getFullYear()
  month.value = now.getMonth() + 1
  selectedDate.value = todayStr()
  loadMonth()
  selectDate(todayStr())
}

// ─── 加载月度统计 ───
async function loadMonth() {
  loading.value = true
  try {
    monthStats.value = await getCalendarStats(year.value, month.value)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await loadMonth()
  await selectDate(todayStr())
})

// ─── 点击某天查看详情 ───
async function selectDate(dateStr: string) {
  selectedDate.value = dateStr
  summaryLoading.value = true
  try {
    selectedSummary.value = await getDailySummary(dateStr)
  } finally {
    summaryLoading.value = false
  }
}

// ─── 生成日历格子 ───
// 周一开头，前面补空位
const cells = computed(() => {
  const total = daysInMonth(year.value, month.value)
  const leading = firstWeekday(year.value, month.value) - 1  // 周一=0
  const result: { day: number | null; dateStr: string | null }[] = []

  // 前面的空位
  for (let i = 0; i < leading; i++) {
    result.push({ day: null, dateStr: null })
  }
  // 每天
  for (let d = 1; d <= total; d++) {
    const dateStr = `${year.value}-${String(month.value).padStart(2, '0')}-${String(d).padStart(2, '0')}`
    result.push({ day: d, dateStr })
  }
  return result
})

// 某天的统计状态
function dayStat(dateStr: string): CalendarDayStat | null {
  return monthStats.value[dateStr] || null
}

// 某天的完成状态：'all' 全完成 | 'partial' 有遗留 | null 无记录
function dayStatus(dateStr: string): 'all' | 'partial' | null {
  const s = dayStat(dateStr)
  if (!s || s.total === 0) return null
  return s.pending === 0 ? 'all' : 'partial'
}

// 跳转到该天的每日待办页
function openDay(dateStr: string) {
  router.push({ path: '/daily', query: { date: dateStr } })
}
</script>

<template>
  <div class="p-4 md:p-6 max-w-5xl mx-auto space-y-4 md:space-y-6">
    <!-- 顶部标题 + 年月切换 -->
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-[var(--text-primary)]">日历</h1>
        <p class="text-sm text-[var(--text-secondary)] mt-0.5">查看每天待办完成情况</p>
      </div>
      <div class="flex items-center gap-2">
        <button @click="prevMonth" class="p-2.5 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors">
          <ChevronLeft :size="16" />
        </button>
        <div class="flex items-center gap-1 px-3 py-1.5 rounded-lg border border-[var(--border-color)] text-sm font-medium">
          <select
            v-model.number="year"
            @change="loadMonth"
            class="bg-transparent outline-none text-sm text-[var(--text-primary)] cursor-pointer"
          >
            <option v-for="y in [year - 3, year - 2, year - 1, year, year + 1, year + 2, year + 3]" :key="y" :value="y">{{ y }}年</option>
          </select>
          <select
            v-model.number="month"
            @change="loadMonth"
            class="bg-transparent outline-none text-sm text-[var(--text-primary)] cursor-pointer"
          >
            <option v-for="m in 12" :key="m" :value="m">{{ m }}月</option>
          </select>
        </div>
        <button @click="nextMonth" class="p-2.5 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors">
          <ChevronRight :size="16" />
        </button>
        <button @click="goToday" class="px-3 py-1.5 text-sm rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors">
          今天
        </button>
      </div>
    </div>

    <!-- 日历主体 -->
    <div class="card p-3 md:p-5">
      <!-- 星期表头 -->
      <div class="grid grid-cols-7 gap-1 mb-2">
        <div v-for="w in ['一', '二', '三', '四', '五', '六', '日']" :key="w"
          class="text-center text-xs text-[var(--text-tertiary)] py-1">
          {{ w }}
        </div>
      </div>

      <!-- 日期格子 -->
      <div v-if="loading" class="flex items-center justify-center h-64">
        <Loader2 :size="24" class="animate-spin text-primary-500" />
      </div>
      <div v-else class="grid grid-cols-7 gap-1">
        <div
          v-for="(cell, i) in cells"
          :key="i"
          @click="cell.dateStr && selectDate(cell.dateStr)"
          :class="[
            'relative h-14 md:h-16 rounded-lg flex flex-col items-center justify-center cursor-pointer transition-colors',
            cell.dateStr === selectedDate
              ? 'bg-primary-500 text-white'
              : cell.dateStr && isToday(cell.dateStr)
                ? 'bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-300'
                : 'hover:bg-[var(--bg-surface-hover)] text-[var(--text-primary)]',
          ]"
        >
          <template v-if="cell.day !== null">
            <span class="text-sm">{{ cell.day }}</span>
            <!-- 完成情况圆点 -->
            <span
              v-if="dayStatus(cell.dateStr!) === 'all'"
              class="mt-1 w-1.5 h-1.5 rounded-full"
              :style="{ background: cell.dateStr === selectedDate ? '#fff' : '#4caf50' }"
            />
            <span
              v-else-if="dayStatus(cell.dateStr!) === 'partial'"
              class="mt-1 w-1.5 h-1.5 rounded-full"
              :style="{ background: cell.dateStr === selectedDate ? '#fff' : '#f59e0b' }"
            />
            <span v-else class="mt-1 w-1.5 h-1.5 rounded-full opacity-0" />
          </template>
        </div>
      </div>

      <!-- 图例 -->
      <div class="flex items-center gap-5 mt-4 pt-4 border-t border-[var(--border-color)] text-xs text-[var(--text-tertiary)]">
        <span class="flex items-center gap-1.5">
          <span class="w-2 h-2 rounded-full" style="background:#4caf50" /> 全部完成
        </span>
        <span class="flex items-center gap-1.5">
          <span class="w-2 h-2 rounded-full" style="background:#f59e0b" /> 有遗留
        </span>
      </div>
    </div>

    <!-- 选中日详情 -->
    <div class="card p-4 md:p-5">
      <div class="flex items-center justify-between mb-4">
        <div>
          <h2 class="text-sm font-medium text-[var(--text-primary)]">{{ formatChinese(selectedDate) }}</h2>
          <p v-if="isToday(selectedDate)" class="text-xs text-[var(--text-tertiary)] mt-0.5">今天</p>
        </div>
        <button
          @click="openDay(selectedDate)"
          class="flex items-center gap-1 text-xs px-3 py-1.5 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] text-[var(--text-secondary)] transition-colors"
        >
          进入当天 <ArrowRight :size="13" />
        </button>
      </div>

      <div v-if="summaryLoading" class="flex items-center justify-center h-24">
        <Loader2 :size="20" class="animate-spin text-primary-500" />
      </div>
      <div v-else-if="selectedSummary">
        <!-- 概览数字 -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          <div class="rounded-lg p-3" style="background: var(--bg-surface-alt)">
            <div class="text-xs text-[var(--text-tertiary)]">总待办</div>
            <div class="text-lg font-medium text-[var(--text-primary)]">{{ selectedSummary.total }}</div>
          </div>
          <div class="rounded-lg p-3" style="background: var(--bg-surface-alt)">
            <div class="text-xs text-[var(--text-tertiary)]">已完成</div>
            <div class="text-lg font-medium text-[var(--status-done)]">{{ selectedSummary.done }}</div>
          </div>
          <div class="rounded-lg p-3" style="background: var(--bg-surface-alt)">
            <div class="text-xs text-[var(--text-tertiary)]">个人区</div>
            <div class="text-lg font-medium text-[var(--text-primary)]">{{ selectedSummary.personalDone }}/{{ selectedSummary.personalTotal }}</div>
          </div>
          <div class="rounded-lg p-3" style="background: var(--bg-surface-alt)">
            <div class="text-xs text-[var(--text-tertiary)]">工作区</div>
            <div class="text-lg font-medium text-[var(--text-primary)]">{{ selectedSummary.workDone }}/{{ selectedSummary.workTotal }}</div>
          </div>
        </div>

        <!-- 完成率条 -->
        <div v-if="selectedSummary.total > 0" class="mb-2">
          <div class="h-2 rounded-full overflow-hidden" style="background: var(--bg-surface-alt)">
            <div
              class="h-full rounded-full transition-all"
              :style="{ width: `${Math.round(selectedSummary.done / selectedSummary.total * 100)}%`, background: '#5b7c99' }"
            />
          </div>
          <p class="text-xs text-[var(--text-tertiary)] mt-1">
            完成率 {{ Math.round(selectedSummary.done / selectedSummary.total * 100) }}%
          </p>
        </div>
        <p v-else class="text-xs text-[var(--text-tertiary)] py-4 text-center">这天还没有待办记录</p>
      </div>
    </div>
  </div>
</template>
