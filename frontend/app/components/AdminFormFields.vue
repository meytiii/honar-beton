<script setup lang="ts">
import type { AdminField } from '~/utils/admin'

const props = withDefaults(
  defineProps<{
    fields: AdminField[]
    form: Record<string, any>
    uid: string
    editing?: boolean
  }>(),
  { editing: false },
)

function selectOptions(f: AdminField): { value: string; label: string }[] {
  const opts = f.options ?? []
  if (f.required) return opts
  return [{ value: '', label: '—' }, ...opts]
}

function toggleMulti(f: AdminField, value: string) {
  const current: string[] = Array.isArray(props.form[f.key]) ? props.form[f.key] : []
  props.form[f.key] = current.includes(value) ? current.filter((v) => v !== value) : [...current, value]
}
</script>

<template>
  <div class="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
    <div v-for="f in fields" :key="f.key" :class="f.full ? 'sm:col-span-2 lg:col-span-3' : ''">
      <label v-if="f.type === 'checkbox'" class="flex items-center gap-2 pt-1 text-sm font-medium text-ink">
        <input v-model="form[f.key]" type="checkbox" class="h-4 w-4 accent-[var(--color-brand)]" :disabled="editing && f.disabledWhenEditing" />
        {{ f.label }}
      </label>
      <template v-else>
        <label :for="`${uid}-${f.key}`" class="label">{{ f.label }}<span v-if="f.required" aria-hidden="true"> *</span></label>

        <div v-if="f.type === 'select'" class="relative">
          <AnimatedDropdown
            :id="`${uid}-${f.key}`"
            :model-value="form[f.key]"
            :options="selectOptions(f)"
            :disabled="editing && f.disabledWhenEditing"
            block
            @update:model-value="form[f.key] = $event ?? ''"
          />
        </div>

        <div v-else-if="f.type === 'multiselect'" class="grid max-h-56 gap-1.5 overflow-y-auto rounded-[10px] border border-line bg-surface p-3 sm:grid-cols-2 lg:grid-cols-3" role="group" :aria-label="f.label">
          <label v-for="opt in f.options ?? []" :key="opt.value" class="flex cursor-pointer items-center gap-2 text-sm text-ink">
            <input
              type="checkbox"
              class="h-4 w-4 accent-[var(--color-brand)]"
              :checked="Array.isArray(form[f.key]) && form[f.key].includes(opt.value)"
              :disabled="editing && f.disabledWhenEditing"
              @change="toggleMulti(f, opt.value)"
            />
            {{ opt.label }}
          </label>
          <p v-if="!(f.options ?? []).length" class="text-xs text-ink-3 sm:col-span-2 lg:col-span-3">گزینه‌ای وجود ندارد.</p>
        </div>

        <div v-else-if="f.type === 'media'">
          <MediaUploader
            :input-id="`${uid}-${f.key}`"
            :model-value="form[f.key]"
            :multiple="f.multiple"
            :label="f.label"
            :disabled="editing && f.disabledWhenEditing"
            @update:model-value="form[f.key] = $event"
          />
        </div>

        <textarea
          v-else-if="f.type === 'textarea' || f.type === 'lines' || f.type === 'json'"
          :id="`${uid}-${f.key}`"
          v-model="form[f.key]"
          class="input min-h-20"
          :class="f.type === 'json' ? 'font-mono text-xs' : ''"
          :rows="f.rows ?? (f.type === 'json' ? 5 : 2)"
          :placeholder="f.placeholder"
          :dir="f.type === 'json' ? 'ltr' : undefined"
          :disabled="editing && f.disabledWhenEditing"
        />

        <input
          v-else
          :id="`${uid}-${f.key}`"
          v-model="form[f.key]"
          class="input"
          :class="f.ltr ? 'input-ltr' : ''"
          :type="f.type === 'number' ? 'number' : 'text'"
          :placeholder="f.placeholder"
          :dir="f.ltr ? 'ltr' : undefined"
          :disabled="editing && f.disabledWhenEditing"
        />

        <p v-if="f.help" class="mt-1 text-xs leading-6 text-ink-3">{{ f.help }}</p>
      </template>
    </div>
  </div>
</template>
