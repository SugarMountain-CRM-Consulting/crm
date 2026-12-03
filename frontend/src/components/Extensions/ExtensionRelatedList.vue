<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Tab with the records of a module on a CRM record. -->
<template>
  <div class="flex flex-col gap-3 px-3 py-4 sm:px-10">
    <div class="flex items-center justify-between">
      <div class="text-lg-medium text-ink-gray-9">
        {{ __(extension.label) }}
        <span v-if="records.data" class="ml-1 text-base text-ink-gray-5">
          {{ records.data.length }}{{ records.hasNextPage ? '+' : '' }}
        </span>
      </div>
      <Button
        v-if="extension.can_create"
        :label="__('New {0}', [__(extension.label_singular)])"
        iconLeft="lucide-plus"
        @click="create"
      />
    </div>
    <ListView
      v-if="records.data?.length"
      :columns="columns"
      :rows="records.data"
      row-key="name"
      :options="{
        selectable: false,
        showTooltip: false,
        getRowRoute: rowOptions.getRoute,
        onRowClick: rowOptions.onClick,
      }"
    />
    <EmptyState
      v-else-if="!records.loading"
      :name="extension.label"
      :icon="extension.icon"
      :description="__('No {0} linked yet.', [__(extension.label)])"
    />
    <Button
      v-if="records.hasNextPage"
      class="self-start"
      :label="__('Load More')"
      :loading="records.loading"
      @click="records.next()"
    />
  </div>
</template>

<script setup>
// Records of a DocType added by another app (hook crm_extensions) that link to this CRM record.
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { getMeta } from '@/stores/meta'
import { extensionDeskUrl, extensionRowOptions } from '@/stores/extensions'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { Button, createListResource } from 'frappe-ui'
import { ListView } from 'frappe-ui/experimental'
import { computed, watch } from 'vue'

const props = defineProps({
  extension: { type: Object, required: true }, // {doctype, label, slug, fieldname, title_field, ...}
  docname: { type: String, required: true },
})

const rowOptions = extensionRowOptions(props.extension)
const { doctypeMeta } = getMeta(props.extension.doctype)
const { showModal } = useDoctypeModal()

const LIST_TYPES = ['Data', 'Select', 'Link', 'Date', 'Datetime', 'Currency', 'Float', 'Int', 'Percent', 'Check']

const listFields = computed(() => {
  const fields = doctypeMeta.value?.fields || []
  const title = props.extension.title_field
  const inList = fields
    .filter((f) => f.in_list_view && LIST_TYPES.includes(f.fieldtype) && f.fieldname !== title)
    .map((f) => ({ key: f.fieldname, label: __(f.label) }))
  return [{ key: title, label: __(fields.find((f) => f.fieldname === title)?.label || 'Name') }, ...inList].slice(0, 6)
})

const columns = computed(() => listFields.value.map((c, i) => ({ ...c, width: i === 0 ? '16rem' : '10rem' })))

const records = createListResource({
  doctype: props.extension.doctype,
  fields: ['name', props.extension.title_field],
  filters: { [props.extension.fieldname]: props.docname },
  orderBy: 'modified desc',
  pageLength: 50,
  auto: true,
})

// refetch with all list columns once the meta is known
watch(
  () => listFields.value.map((c) => c.key).join(),
  (key, oldKey) => {
    if (!key || key === oldKey) return
    records.update({ fields: ['name', ...listFields.value.map((c) => c.key)] })
    records.reload()
  },
  { immediate: true },
)

function create() {
  const defaults = { [props.extension.fieldname]: props.docname }
  if (props.extension.open_in_desk) {
    window.open(extensionDeskUrl(props.extension, null, defaults), '_blank')
    return
  }
  showModal({
    doctype: props.extension.doctype,
    title: __('New {0}', [__(props.extension.label_singular)]),
    defaults,
    callbacks: { afterInsert: () => records.reload() },
  })
}
</script>
