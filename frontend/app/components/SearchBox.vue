<script setup lang="ts">
// Drop-in in-page search: the listing pages' expanding «جستجو» pill (SearchPill, light) without suggestions.
// v-model holds the query and updates live while typing; closing the pill keeps the query.
const props = withDefaults(
  defineProps<{
    idPrefix?: string
    placeholder?: string
    label?: string
  }>(),
  { idPrefix: undefined, placeholder: 'جست‌وجو…', label: 'جست‌وجو' },
)

const query = defineModel<string>({ default: '' })
const emit = defineEmits<{ submit: [q: string]; close: [] }>()

const uid = useId()
const open = ref(false)
const prefix = computed(() => props.idPrefix ?? `search-${uid}`)
</script>

<template>
  <SearchPill
    v-model:open="open"
    v-model:query="query"
    :id-prefix="prefix"
    :placeholder="placeholder"
    :label="label"
    variant="light"
    class="min-w-0 max-w-full"
    @submit="emit('submit', $event)"
    @close="emit('close')"
  />
</template>
