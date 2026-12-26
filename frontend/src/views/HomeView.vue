<script setup lang="ts">
/**
 * 总览面板 - 首页
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 展示：
 *  - 今日待办入口卡片（永远指向当天）
 *  - 按父主题分组的卡片（工作/学习/观察 + 用户自定义的父主题）
 *  - 支持新建父主题、编辑/删除自定义父主题、在指定父主题下新建主题
 */
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useDataStore } from '@/stores/data'
import { Plus, Sparkles, Loader2, ListTodo, FolderPlus, Pencil } from '@lucide/vue'
import AddTopicDialog from '@/components/AddTopicDialog.vue'
import AddCategoryDialog from '@/components/AddCategoryDialog.vue'
import EditCategoryDialog from '@/components/EditCategoryDialog.vue'
import { getDailySummary } from '@/api'
import type { DailySummary, Category } from '@/types'
import { formatChinese, todayStr } from '@/composables/useDate'

const router = useRouter()
const data = useDataStore()
const ready = ref(false)

// 新建主题对话框（可指定默认选中的父主题）
const showAddTopic = ref(false)
const addTopicCategoryId = ref<number | null>(null)
// 新建父主题对话框
const showAddCategory = ref(false)
// 正在编辑的父主题（仅自定义父主题可编辑）
const editingCategory = ref<Category | null>(null)

// 今日待办汇总（顶部入口卡片）
const todaySummary = ref<DailySummary | null>(null)

onMounted(async () => {
  if (data.categories.length === 0) await data.loadCategories()
  if (data.topics.length === 0) await data.loadTopics()
  // 加载今日待办汇总（不依赖主题数据）
  try {
    todaySummary.value = await getDailySummary()
  } catch {
    todaySummary.value = null
  }
  ready.value = true
})

// 按父主题聚合（仅分组，不加载所有任务）
const categoryStats = computed(() => {
  return data.categories.map(cat => {
    const catTopics = data.topics.filter(t => t.categoryId === cat.id)
    return {
      ...cat,
      topicCount: catTopics.length,
      topics: catTopics,
    }
  })
})

function goTopic(topicId: number) {
  data.selectTopic(topicId)
  router.push(`/topic/${topicId}`)
}

function goDaily() {
  router.push('/daily')
}

/** 打开「新建主题」对话框；可传入父主题 ID，让该父主题默认被选中 */
function openAddTopic(categoryId?: number) {
  addTopicCategoryId.value = categoryId ?? null
  showAddTopic.value = true
}
</script>

<template>
  <div v-if="!ready" class="flex items-center justify-center h-64">
    <Loader2 :size="24" class="animate-spin text-primary-500" />
  </div>

  <div v-else class="p-4 md:p-6 max-w-5xl mx-auto space-y-4 md:space-y-6">
    <!-- 页面标题 -->
    <div class="flex items-center justify-between flex-wrap gap-3">
      <div>
        <h1 class="text-xl font-bold text-[var(--text-primary)]">总览面板</h1>
        <p class="text-sm text-[var(--text-secondary)] mt-0.5">结构化记录工作、学习与生活观察</p>
      </div>
      <div class="flex items-center gap-2 w-full sm:w-auto">
        <button
          @click="showAddCategory = true"
          class="flex-1 sm:flex-none flex items-center justify-center gap-1.5 px-3 sm:px-4 py-2 text-[13px] sm:text-sm font-medium rounded-lg border border-[var(--border-color)] bg-[var(--bg-surface)] hover:bg-[var(--bg-surface-hover)] text-[var(--text-secondary)] transition-colors"
        >
          <FolderPlus :size="16" /> 新建父主题
        </button>
        <button
          @click="openAddTopic()"
          class="btn-magnetic flex-1 sm:flex-none flex items-center justify-center gap-1.5 px-3 sm:px-4 py-2 text-[13px] sm:text-sm font-medium bg-primary-500 text-white rounded-lg hover:bg-primary-600"
        >
          <Plus :size="16" /> 新建主题
        </button>
      </div>
    </div>

    <!-- 今日待办入口卡片 -->
    <div
      class="card p-4 md:p-5 flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-5 cursor-pointer hover:border-primary-200 dark:hover:border-primary-800 transition-colors"
      @click="goDaily"
    >
      <!-- 日期块 -->
      <div class="flex items-center gap-3 sm:block sm:text-center sm:pr-5 sm:border-r border-b sm:border-b-0 border-[var(--border-color)] pb-3 sm:pb-0">
        <div class="text-xs text-[var(--text-tertiary)]">{{ todayStr().slice(5, 7) }}月</div>
        <div class="text-3xl font-bold text-[var(--text-primary)] leading-tight">{{ todayStr().slice(8, 10) }}</div>
        <div class="text-xs text-[var(--text-tertiary)]">{{ formatChinese(todayStr()).split(' · ')[1] || '' }}</div>
      </div>

      <!-- 分区待完成数量 -->
      <div class="flex-1">
        <div class="flex items-center gap-2 mb-3">
          <ListTodo :size="16" class="text-primary-500" />
          <h3 class="font-semibold text-sm text-[var(--text-primary)]">今日待办</h3>
        </div>
        <div class="flex gap-6">
          <div>
            <div class="text-xs text-[var(--text-tertiary)] mb-1">工作区</div>
            <div class="flex items-baseline gap-1.5">
              <span class="text-xl font-semibold text-[var(--text-primary)]">{{ todaySummary?.workTotal ?? 0 }}</span>
              <span class="text-xs text-[var(--text-tertiary)]">项待完成</span>
            </div>
          </div>
          <div>
            <div class="text-xs text-[var(--text-tertiary)] mb-1">个人区</div>
            <div class="flex items-baseline gap-1.5">
              <span class="text-xl font-semibold text-[var(--text-primary)]">{{ todaySummary?.personalTotal ?? 0 }}</span>
              <span class="text-xs text-[var(--text-tertiary)]">项待完成</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 进入按钮 -->
      <div class="shrink-0">
        <span class="hidden sm:inline-flex items-center gap-1 text-sm px-4 py-2 rounded-lg bg-primary-500 text-white hover:bg-primary-600 transition-colors">
          进入每日待办
          <Sparkles :size="14" />
        </span>
      </div>
    </div>

    <!-- 父主题卡片网格 -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div
        v-for="stat in categoryStats"
        :key="stat.id"
        class="card p-4 md:p-5 space-y-4 hover:border-primary-200 dark:hover:border-primary-800 transition-colors"
      >
        <!-- 父主题头部 -->
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2.5">
            <span class="text-2xl">{{ stat.icon }}</span>
            <div>
              <h3 class="font-semibold text-[var(--text-primary)]">{{ stat.name }}</h3>
              <p class="text-xs text-[var(--text-tertiary)]">{{ stat.topicCount }} 个主题</p>
            </div>
          </div>
          <!-- 自定义父主题才有编辑入口 -->
          <button
            v-if="stat.isCustom"
            @click="editingCategory = stat"
            class="p-1 rounded hover:bg-[var(--bg-surface-hover)] text-[var(--text-tertiary)] hover:text-primary-500 transition-colors"
            title="编辑父主题"
          >
            <Pencil :size="14" />
          </button>
        </div>

        <!-- 主题列表 -->
        <div v-if="stat.topics.length > 0" class="space-y-1.5">
          <p class="text-xs font-medium text-[var(--text-tertiary)] uppercase">主题</p>
          <button
            v-for="topic in stat.topics"
            :key="topic.id"
            @click="goTopic(topic.id)"
            class="w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm hover:bg-[var(--bg-surface-hover)] transition-colors group"
          >
            <span class="text-[var(--text-primary)]">{{ topic.name }}</span>
            <span class="text-xs text-[var(--text-tertiary)] opacity-0 group-hover:opacity-100 transition-opacity flex items-center gap-1">
              <Sparkles :size="12" /> 进入
            </span>
          </button>
        </div>
        <div v-else class="py-4 text-center text-xs text-[var(--text-tertiary)]">
          暂无主题
        </div>

        <!-- 在父主题下新建主题 -->
        <button
          @click="openAddTopic(stat.id)"
          class="w-full flex items-center justify-center gap-1 py-1.5 text-xs rounded-lg border border-dashed border-[var(--border-color)] text-[var(--text-tertiary)] hover:text-primary-500 hover:border-primary-300 transition-colors"
        >
          <Plus :size="12" /> 添加主题
        </button>
      </div>
    </div>
  </div>

  <!-- 新建主题对话框（传入默认父主题） -->
  <AddTopicDialog
    v-if="showAddTopic"
    :default-category-id="addTopicCategoryId"
    @close="showAddTopic = false"
  />

  <!-- 新建父主题对话框 -->
  <AddCategoryDialog v-if="showAddCategory" @close="showAddCategory = false" />

  <!-- 编辑父主题对话框 -->
  <EditCategoryDialog
    v-if="editingCategory"
    :category="editingCategory"
    @close="editingCategory = null"
  />
</template>
