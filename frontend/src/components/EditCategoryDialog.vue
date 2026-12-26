<script setup lang="ts">
/**
 * 编辑父主题对话框 — 改名 / 换图标 / 删除（仅用户自定义的父主题）
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 系统预置的「工作/学习/观察」不会显示编辑入口，后端也会拒绝修改。
 */
import { ref, computed } from 'vue'
import { X, Save, Trash2, Loader2 } from '@lucide/vue'
import { useDataStore } from '@/stores/data'
import { getErrorMessage } from '@/utils/error'
import type { Category } from '@/types'

const props = defineProps<{ category: Category }>()
const emit = defineEmits<{ close: [] }>()

const data = useDataStore()

const name = ref(props.category.name)
const icon = ref(props.category.icon)
const saving = ref(false)
const errorMsg = ref('')
const showDeleteConfirm = ref(false)

const presetIcons = ['💼', '📚', '🔍', '💰', '🏃', '🎨', '🍳', '✈️', '🏠', '❤️', '🌱', '🎯', '📝', '🎵', '🧘', '💡']

const hasChanges = computed(() =>
  name.value.trim() !== props.category.name || icon.value !== props.category.icon
)

async function save() {
  if (!name.value.trim() || saving.value) return
  saving.value = true
  errorMsg.value = ''
  try {
    await data.editCategory(props.category.id, {
      name: name.value.trim(),
      icon: icon.value,
    })
    emit('close')
  } catch (e) {
    errorMsg.value = getErrorMessage(e, '保存失败，请重试')
  } finally {
    saving.value = false
  }
}

async function remove() {
  saving.value = true
  errorMsg.value = ''
  try {
    await data.removeCategory(props.category.id)
    emit('close')
  } catch (e) {
    // 如果父主题下还有主题，后端会返回 400 提示先处理
    errorMsg.value = getErrorMessage(e, '删除失败，请重试')
    showDeleteConfirm.value = false
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center p-4">
    <div class="absolute inset-0 bg-black/30" @click="emit('close')" />
    <div class="card relative w-full max-w-md max-h-[90dvh] overflow-y-auto p-5 sm:p-6 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-lg font-semibold text-[var(--text-primary)]">编辑父主题</h3>
        <button @click="emit('close')" class="p-1 rounded hover:bg-[var(--bg-surface-hover)] text-[var(--text-tertiary)]">
          <X :size="18" />
        </button>
      </div>

      <div class="space-y-3">
        <div>
          <label class="block text-xs font-medium text-[var(--text-secondary)] mb-1">父主题名称</label>
          <input
            v-model="name"
            type="text"
            class="w-full px-3 py-2 text-sm rounded-lg border border-[var(--border-color)] bg-[var(--bg-surface-alt)] focus:outline-none focus:ring-2 focus:ring-primary-500/30 text-[var(--text-primary)]"
            @keyup.enter="save"
          />
        </div>

        <div>
          <label class="block text-xs font-medium text-[var(--text-secondary)] mb-1">图标</label>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="emoji in presetIcons"
              :key="emoji"
              @click="icon = emoji"
              :class="[
                'w-9 h-9 rounded-lg text-lg flex items-center justify-center transition-colors',
                icon === emoji
                  ? 'bg-primary-500/15 ring-2 ring-primary-500'
                  : 'bg-[var(--bg-surface-alt)] hover:bg-[var(--bg-surface-hover)]',
              ]"
              type="button"
            >
              {{ emoji }}
            </button>
          </div>
        </div>
      </div>

      <p v-if="errorMsg" class="text-xs text-red-500">{{ errorMsg }}</p>

      <!-- 操作按钮 -->
      <div class="flex gap-2">
        <button
          @click="save"
          :disabled="!hasChanges || !name.trim() || saving"
          class="btn-magnetic flex-1 flex items-center justify-center gap-1.5 py-2 text-sm font-medium bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <Loader2 v-if="saving" :size="14" class="animate-spin" />
          <Save v-else :size="14" />
          {{ saving ? '保存中...' : '保存' }}
        </button>

        <button
          v-if="!showDeleteConfirm"
          @click="showDeleteConfirm = true"
          class="btn-magnetic px-3 py-2 text-sm font-medium border border-red-200 dark:border-red-800 text-red-500 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20"
          title="删除父主题"
        >
          <Trash2 :size="14" />
        </button>
      </div>

      <!-- 删除确认 -->
      <div v-if="showDeleteConfirm" class="border border-red-200 dark:border-red-800 rounded-lg bg-red-50 dark:bg-red-900/20 p-3 space-y-2">
        <p class="text-sm text-red-600 dark:text-red-400">
          确定删除父主题「{{ category.name }}」？此操作不可撤销。
        </p>
        <p class="text-xs text-red-500/80">如果下面还有主题，需要先删除或移走这些主题才能删除。</p>
        <div class="flex gap-2">
          <button
            @click="showDeleteConfirm = false"
            class="flex-1 py-1.5 text-xs font-medium rounded border border-[var(--border-color)] text-[var(--text-secondary)] hover:bg-[var(--bg-surface-hover)]"
          >
            取消
          </button>
          <button
            @click="remove"
            :disabled="saving"
            class="flex-1 py-1.5 text-xs font-medium rounded bg-red-500 text-white hover:bg-red-600 disabled:opacity-40"
          >
            {{ saving ? '删除中...' : '确认删除' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
