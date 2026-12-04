<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Generic list page of a module. -->
<template>
  <template v-if="extension">
    <LayoutHeader>
      <template #left-header>
        <ViewBreadcrumbs
          v-model="viewControls"
          routeName="ExtensionList"
          :label="__(extension.label)"
          :routeParams="{ doctype: extension.slug }"
        />
      </template>
      <template #right-header>
        <CustomActions
          v-if="listViewRef?.customListActions"
          :actions="listViewRef.customListActions"
        />
        <Button
          v-if="extension.can_create"
          variant="solid"
          :label="__('Create')"
          iconLeft="lucide-plus"
          @click="create()"
        />
      </template>
    </LayoutHeader>
    <ViewControls
      ref="viewControls"
      v-model="list"
      v-model:loadMore="loadMore"
      v-model:resizeColumn="triggerResize"
      v-model:updatedPageCount="updatedPageCount"
      :doctype="extension.doctype"
      :options="{
        allowedViews: ['list', 'group_by', 'kanban'],
        pageTitle: __(extension.label),
      }"
    />
    <KanbanView
      v-if="route.params.viewType == 'kanban'"
      v-model="list"
      :options="{
        ...extensionRowOptions(extension),
        onNewClick: (column) => create(column),
      }"
      @update="(data) => viewControls.updateKanbanSettings(data)"
      @loadMore="(columnName) => viewControls.loadMoreKanban(columnName)"
    />
    <ExtensionListView
      v-else-if="list.data && rows.length"
      ref="listViewRef"
      v-model="list.data.page_length_count"
      v-model:list="list"
      :extension="extension"
      :rows="rows"
      :columns="columns"
      :options="{
        showTooltip: false,
        resizeColumn: true,
        rowCount: list.data.row_count,
        totalCount: list.data.total_count,
      }"
      @loadMore="() => loadMore++"
      @columnWidthUpdated="() => triggerResize++"
      @updatePageCount="(count) => (updatedPageCount = count)"
      @applyFilter="(data) => viewControls.applyFilter(data)"
      @selectionsChanged="(s) => viewControls.updateSelections(s)"
    />
    <EmptyState
      v-else-if="list.data && !rows.length"
      :name="extension.label"
      :title="__('No {0} yet', [__(extension.label)])"
      :filtered="!!Object.keys(list.params?.filters || {}).length"
      :importDoctype="extension.can_create ? extension.doctype : ''"
      :onCreate="extension.can_create ? () => create() : null"
    />
  </template>
  <ErrorPage
    v-else
    :errorTitle="__('Not found')"
    :errorMessage="__('This module does not exist or you have no access to it.')"
  />
</template>

<script setup>
// Generic list page for DocTypes added by other apps (hook crm_extensions):
// the same ViewControls (filters, sort, columns, saved views, list / group by / kanban) as Deals.
import ErrorPage from '@/components/ErrorPage.vue'
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import CustomActions from '@/components/CustomActions.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import KanbanView from '@/components/Kanban/KanbanView.vue'
import ExtensionListView from '@/components/ListViews/ExtensionListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { getMeta } from '@/stores/meta'
import {
  getExtensionBySlug,
  extensionDeskUrl,
  extensionRecordRoute,
  extensionRowOptions,
} from '@/stores/extensions'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { formatDate } from '@/utils'
import { timestampCell } from '@/composables/useTimelinePreferences'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const extension = getExtensionBySlug(route.params.doctype)

const { getFormattedPercent, getFormattedFloat, getFormattedCurrency } = getMeta(
  extension?.doctype || '',
)
const { showModal } = useDoctypeModal()

const listViewRef = ref(null)
const viewControls = ref(null)
// list data is loaded in the ViewControls component
const list = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)

function parseRow(record, columns, viewType) {
  const key = viewType === 'kanban' ? 'fieldname' : 'key'
  const type = viewType === 'kanban' ? 'fieldtype' : 'type'
  const out = {}
  list.value.data.rows.forEach((row) => {
    out[row] = record[row]
    const fieldType = columns?.find((col) => (col[key] || col.value) == row)?.[type]
    if (fieldType && ['Date', 'Datetime'].includes(fieldType) && !['modified', 'creation'].includes(row)) {
      out[row] = formatDate(record[row], '', true, fieldType == 'Datetime')
    } else if (fieldType == 'Currency') {
      out[row] = getFormattedCurrency(row, record)
    } else if (fieldType == 'Float') {
      out[row] = getFormattedFloat(row, record)
    } else if (fieldType == 'Percent') {
      out[row] = getFormattedPercent(row, record)
    } else if (['modified', 'creation'].includes(row)) {
      out[row] = timestampCell(record[row])
    }
  })
  return out
}

const rows = computed(() => {
  const data = list.value?.data
  if (!data?.data) return []
  if (data.view_type === 'group_by') {
    const field = data.group_by_field
    if (!field?.fieldname) return []
    return (field.options || []).map((option) => ({
      label: field.label,
      group: option || __(' '),
      collapsed: false,
      rows: data.data
        .filter((r) => (option ? r[field.fieldname] == option : !r[field.fieldname]))
        .map((r) => parseRow(r, data.columns, 'list')),
    }))
  }
  if (data.view_type === 'kanban') return []
  return data.data.map((r) => parseRow(r, data.columns, 'list'))
})

const columns = computed(() => {
  const cols = list.value?.data?.columns || []
  return cols.map((col, i) => (i === cols.length - 1 ? { ...col, align: 'right' } : col))
})

function create(column) {
  const defaults = {}
  const columnField = list.value?.params?.column_field
  if (column && columnField) defaults[columnField] = column.column.name
  if (extension.open_in_desk) {
    window.open(extensionDeskUrl(extension, null, defaults), '_blank')
    return
  }
  showModal({
    doctype: extension.doctype,
    title: __('New {0}', [__(extension.label_singular)]),
    defaults,
    callbacks: {
      afterInsert: (doc) => doc?.name && router.push(extensionRecordRoute(extension, doc.name)),
    },
  })
}
</script>
