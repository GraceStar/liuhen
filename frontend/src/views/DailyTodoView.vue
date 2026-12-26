<script setup lang="ts">
/**
 * 每日待办页 — 工作区 / 个人区左右并列的每日待办
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 功能：
 *  - 左右两栏：左个人区、右工作区
 *  - 每区可添加待办、勾选完成（灰掉沉底）、删除
 *  - 跨天遗留项显示「开始于 xx/xx」
 *  - 顶部可切换日期（‹ 今天 ›），也可从日历跳转过来
 */
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getDailyTodos, createDailyTodo, updateDailyTodo, deleteDailyTodo,
} from '@/api'
import type { DailyTodo, DailyZone } from '@/types'
import { todayStr, addDays, formatChinese, formatShort, isToday } from '@/composables/useDate'
import { Plus, Trash2, Check, ChevronLeft, ChevronRight, Loader2, Briefcase, User } from '@lucide/vue'

const route = useRoute()
const router = useRouter()

// 当前查看的日期（默认今天；从路由 query.date 或日历跳转传入）
const currentDate = ref<string>(
  (route.query.date as string) || todayStr()
)

// 两个分区的待办数据
const todos = ref<DailyTodo[]>([])
const loading = ref(false)

// 各分区新增输入框的临时文本
const newTitlePersonal = ref('')
const newTitleWork = ref('')

// 各分区输入框的 DOM 引用，用于「点加号但没输入时自动聚焦」
const personalInput = ref<HTMLInputElement | null>(null)
const workInput = ref<HTMLInputElement | null>(null)

// ─── 按分区拆分（未完成在前，已完成沉底，由后端排序保证） ───
const personalTodos = computed(() => todos.value.filter(t => t.zone === 'personal'))
const workTodos = computed(() => todos.value.filter(t => t.zone === 'work'))

// 各分区未完成数量（用于分区标题角标）
const personalPending = computed(() => personalTodos.value.filter(t => !t.done).length)
const workPending = computed(() => workTodos.value.filter(t => !t.done).length)

// ─── 加载某天的待办 ───
async function load() {
  loading.value = true
  try {
    // 后端在请求「今天」时自动滚动遗留项
    todos.value = await getDailyTodos(currentDate.value)
  } finally {
    loading.value = false
  }
}

onMounted(load)

// 监听路由 query.date 变化（从日历跳转过来时）
watch(() => route.query.date, (v) => {
  if (v) {
    currentDate.value = v as string
    load()
  }
})

// ─── 切换日期 ───
function goPrev() {
  currentDate.value = addDays(currentDate.value, -1)
  load()
}
function goNext() {
  currentDate.value = addDays(currentDate.value, 1)
  load()
}
function goToday() {
  currentDate.value = todayStr()
  load()
}

// ─── 添加待办 ───
async function handleAdd(zone: DailyZone) {
  const title = (zone === 'personal' ? newTitlePersonal.value : newTitleWork.value).trim()

  // 输入框为空时：不是静默无反应，而是聚焦到输入框，让用户先输入
  if (!title) {
    if (zone === 'personal') personalInput.value?.focus()
    else workInput.value?.focus()
    return
  }

  const todo = await createDailyTodo({ title, zone, date: currentDate.value })
  todos.value.push(todo)

  // 清空输入框，并保持焦点方便连续录入
  if (zone === 'personal') {
    newTitlePersonal.value = ''
    personalInput.value?.focus()
  } else {
    newTitleWork.value = ''
    workInput.value?.focus()
  }
}

// ─── 勾选完成 / 取消 ───
async function toggleDone(todo: DailyTodo) {
  const updated = await updateDailyTodo(todo.id, { done: !todo.done })
  const idx = todos.value.findIndex(t => t.id === todo.id)
  if (idx >= 0) todos.value[idx] = updated
}

// ─── 删除 ───
async function handleDelete(todo: DailyTodo) {
  if (!confirm(`删除待办「${todo.title}」？`)) return
  await deleteDailyTodo(todo.id)
  todos.value = todos.value.filter(t => t.id !== todo.id)
}

// 是否查看的是今天（今天才显示「今天」按钮和遗留滚动提示）
const viewingToday = computed(() => isToday(currentDate.value))
</script>

<template>
  <div class="p-4 md:p-6 max-w-5xl mx-auto space-y-4 md:space-y-6">
    <!-- 顶部标题 + 日期切换 -->
    <div class="flex items-center justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-xl font-bold text-[var(--text-primary)]">每日待办</h1>
        <p class="text-sm text-[var(--text-secondary)] mt-0.5">{{ formatChinese(currentDate) }}</p>
      </div>
      <div class="flex items-center gap-2">
        <button @click="goPrev" class="p-2.5 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors">
          <ChevronLeft :size="16" />
        </button>
        <button
          @click="goToday"
          :disabled="viewingToday"
          class="px-3 py-2 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors disabled:opacity-50 disabled:cursor-default"
        >
          今天
        </button>
        <button @click="goNext" class="p-2.5 rounded-lg border border-[var(--border-color)] hover:bg-[var(--bg-surface-hover)] transition-colors">
          <ChevronRight :size="16" />
        </button>
      </div>
    </div>

    <!-- 遗留提示（仅今天显示） -->
    <p v-if="viewingToday" class="text-xs text-[var(--text-tertiary)] -mt-2">
      昨天未完成的事项已自动带到今天，可在下方看到「开始于」标注
    </p>

    <!-- 加载中 -->
    <div v-if="loading" class="flex items-center justify-center h-64">
      <Loader2 :size="24" class="animate-spin text-primary-500" />
    </div>

    <!-- 左右两栏 -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <!-- ─── 个人区（左） ─── -->
      <div class="card overflow-hidden flex flex-col">
        <div class="flex items-center justify-between px-4 py-3 border-b border-[var(--border-color)]">
          <div class="flex items-center gap-2">
            <User :size="16" class="text-primary-500" />
            <span class="font-medium text-sm text-[var(--text-primary)]">个人区</span>
            <span v-if="personalPending" class="text-xs px-1.5 py-0.5 rounded-full bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-300">
              {{ personalPending }}
            </span>
          </div>
        </div>

        <!-- 待办列表 -->
        <div class="flex-1 px-3 py-2 space-y-0.5 max-h-[42vh] md:max-h-[460px] overflow-y-auto">
          <div
            v-for="todo in personalTodos"
            :key="todo.id"
            class="group flex items-start gap-2.5 px-2 py-2.5 rounded-lg hover:bg-[var(--bg-surface-hover)] transition-colors"
          >
            <!-- 完成勾选框 -->
            <button
              @click="toggleDone(todo)"
              :class="[
                'w-6 h-6 md:w-5 md:h-5 mt-0.5 rounded-md border flex items-center justify-center shrink-0 transition-colors',
                todo.done
                  ? 'bg-primary-500 border-primary-500 text-white'
                  : 'border-[var(--border-color)] hover:border-primary-400',
              ]"
            >
              <Check v-if="todo.done" :size="13" />
            </button>

            <!-- 标题 + 开始日期 -->
            <div class="flex-1 min-w-0">
              <p :class="[
                'text-sm break-words',
                todo.done ? 'text-[var(--text-tertiary)] line-through' : 'text-[var(--text-primary)]',
              ]">
                {{ todo.title }}
              </p>
              <p v-if="todo.startDate !== todo.todoDate" class="text-xs text-[var(--text-tertiary)] mt-0.5">
                开始于 {{ formatShort(todo.startDate) }}
              </p>
            </div>

            <!-- 删除 -->
            <button
              @click="handleDelete(todo)"
              class="p-1.5 md:p-1 rounded opacity-100 md:opacity-0 md:group-hover:opacity-100 hover:bg-red-50 dark:hover:bg-red-900/20 text-[var(--text-tertiary)] hover:text-red-500 transition-all"
              title="删除"
            >
              <Trash2 :size="14" />
            </button>
          </div>

          <p v-if="personalTodos.length === 0" class="py-8 text-center text-xs text-[var(--text-tertiary)]">
            暂无个人待办
          </p>
        </div>

        <!-- 添加输入框 -->
        <div class="px-4 py-3 border-t border-[var(--border-color)] flex items-center gap-2">
          <input
            ref="personalInput"
            v-model="newTitlePersonal"
            @keydown.enter="handleAdd('personal')"
            type="text"
            placeholder="添加个人待办…"
            class="flex-1 text-sm bg-transparent outline-none placeholder:text-[var(--text-tertiary)] text-[var(--text-primary)]"
          />
          <button
            @click="handleAdd('personal')"
            class="p-2 rounded-lg bg-primary-500 text-white hover:bg-primary-600 transition-colors"
            title="添加"
          >
            <Plus :size="16" />
          </button>
        </div>
      </div>

      <!-- ─── 工作区（右） ─── -->
      <div class="card overflow-hidden flex flex-col">
        <div class="flex items-center justify-between px-4 py-3 border-b border-[var(--border-color)]">
          <div class="flex items-center gap-2">
            <Briefcase :size="16" class="text-primary-500" />
            <span class="font-medium text-sm text-[var(--text-primary)]">工作区</span>
            <span v-if="workPending" class="text-xs px-1.5 py-0.5 rounded-full bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-300">
              {{ workPending }}
            </span>
          </div>
        </div>

        <!-- 待办列表 -->
        <div class="flex-1 px-3 py-2 space-y-0.5 max-h-[460px] overflow-y-auto">
          <div
            v-for="todo in workTodos"
            :key="todo.id"
            class="group flex items-start gap-2.5 px-2 py-2.5 rounded-lg hover:bg-[var(--bg-surface-hover)] transition-colors"
          >
            <button
              @click="toggleDone(todo)"
              :class="[
                'w-6 h-6 md:w-5 md:h-5 mt-0.5 rounded-md border flex items-center justify-center shrink-0 transition-colors',
                todo.done
                  ? 'bg-primary-500 border-primary-500 text-white'
                  : 'border-[var(--border-color)] hover:border-primary-400',
              ]"
            >
              <Check v-if="todo.done" :size="13" />
            </button>

            <div class="flex-1 min-w-0">
              <p :class="[
                'text-sm break-words',
                todo.done ? 'text-[var(--text-tertiary)] line-through' : 'text-[var(--text-primary)]',
              ]">
                {{ todo.title }}
              </p>
              <p v-if="todo.startDate !== todo.todoDate" class="text-xs text-[var(--text-tertiary)] mt-0.5">
                开始于 {{ formatShort(todo.startDate) }}
              </p>
            </div>

            <button
              @click="handleDelete(todo)"
              class="p-1.5 md:p-1 rounded opacity-100 md:opacity-0 md:group-hover:opacity-100 hover:bg-red-50 dark:hover:bg-red-900/20 text-[var(--text-tertiary)] hover:text-red-500 transition-all"
              title="删除"
            >
              <Trash2 :size="14" />
            </button>
          </div>

          <p v-if="workTodos.length === 0" class="py-8 text-center text-xs text-[var(--text-tertiary)]">
            暂无工作待办
          </p>
        </div>

        <!-- 添加输入框 -->
        <div class="px-4 py-3 border-t border-[var(--border-color)] flex items-center gap-2">
          <input
            ref="workInput"
            v-model="newTitleWork"
            @keydown.enter="handleAdd('work')"
            type="text"
            placeholder="添加工作待办…"
            class="flex-1 text-sm bg-transparent outline-none placeholder:text-[var(--text-tertiary)] text-[var(--text-primary)]"
          />
          <button
            @click="handleAdd('work')"
            class="p-2 rounded-lg bg-primary-500 text-white hover:bg-primary-600 transition-colors"
            title="添加"
          >
            <Plus :size="16" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
