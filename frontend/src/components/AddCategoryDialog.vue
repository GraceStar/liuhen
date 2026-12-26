<script setup lang="ts">
/**
 * 新建父主题对话框 — 创建一个与「工作/学习/观察」并列的父主题
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 父主题（后端叫 Category）是主题的上一层容器，
 * 比如用户想加一个「财务」或「运动」，就可以在这里创建。
 */
import { ref, computed } from 'vue'
import { X, Plus, Loader2 } from '@lucide/vue'
import { useDataStore } from '@/stores/data'
import { getErrorMessage } from '@/utils/error'
import type { Category } from '@/types'

const emit = defineEmits<{ close: []; created: [category: Category] }>()
const data = useDataStore()

const name = ref('')
const icon = ref('📋')
const saving = ref(false)
const errorMsg = ref('')

// 预设图标（点击选择，也允许在输入框里手输其他 emoji）
const presetIcons = ['💼', '📚', '🔍', '💰', '🏃', '🎨', '🍳', '✈️', '🏠', '❤️', '🌱', '🎯', '📝', '🎵', '🧘', '💡']

const isValid = computed(() => name.value.trim().length > 0)

async function submit() {
  if (!isValid.value || saving.value) return
  saving.value = true
  errorMsg.value = ''
  try {
    const category = await data.createNewCategory(name.value.trim(), icon.value.trim() || '📋')
    emit('created', category)
    emit('close')
  } catch (e) {
    // 显示真实错误原因：同名冲突 / 未登录 / 后端未启动 / 500 等
    errorMsg.value = getErrorMessage(e, '创建失败，请重试')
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
        <h3 class="text-lg font-semibold text-[var(--text-primary)]">新建父主题</h3>
        <button @click="emit('close')" class="p-1 rounded hover:bg-[var(--bg-surface-hover)] text-[var(--text-tertiary)]">
          <X :size="18" />
        </button>
      </div>

      <p class="text-xs text-[var(--text-tertiary)] -mt-2">
        与「工作 / 学习 / 观察」并列的一级分类，下面可以再建主题
      </p>

      <div class="space-y-3">
        <div>
          <label class="block text-xs font-medium text-[var(--text-secondary)] mb-1">父主题名称</label>
          <input
            v-model="name"
            type="text"
            placeholder="如：财务、运动、家庭"
            class="w-full px-3 py-2 text-sm rounded-lg border border-[var(--border-color)] bg-[var(--bg-surface-alt)] focus:outline-none focus:ring-2 focus:ring-primary-500/30 text-[var(--text-primary)]"
            @keyup.enter="submit"
            autofocus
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

      <!-- 错误提示 -->
      <p v-if="errorMsg" class="text-xs text-red-500">{{ errorMsg }}</p>

      <button
        @click="submit"
        :disabled="!isValid || saving"
        class="btn-magnetic w-full flex items-center justify-center gap-2 py-2.5 text-sm font-medium bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:opacity-40 disabled:cursor-not-allowed"
      >
        <Loader2 v-if="saving" :size="16" class="animate-spin" />
        <Plus v-else :size="16" />
        {{ saving ? '创建中...' : '创建父主题' }}
      </button>
    </div>
  </div>
</template>
