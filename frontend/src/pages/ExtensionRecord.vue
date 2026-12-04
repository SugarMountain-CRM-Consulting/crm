<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Generic record page of a module. -->
<template>
  <template v-if="extension && document.doc">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="breadcrumbs" />
      </template>
      <template #right-header>
        <CustomActions v-if="document._actions?.length" :actions="document._actions" />
        <Dropdown :options="actions">
          <Button icon="lucide-more-horizontal" />
        </Dropdown>
      </template>
    </LayoutHeader>
    <div ref="parentRef" class="flex h-full">
      <Resizer :parent="$refs.parentRef" class="flex h-full flex-col overflow-hidden border-r">
        <div class="flex items-center gap-4 border-b p-5">
          <Avatar size="3xl" class="h-12 w-12" :label="title" />
          <div class="flex min-w-0 flex-col gap-1">
            <div class="truncate text-2xl-medium text-ink-gray-9">{{ title }}</div>
            <div class="text-base text-ink-gray-5">{{ __(extension.label_singular) }}</div>
          </div>
        </div>
        <div v-if="sections.data" class="flex flex-1 flex-col justify-between overflow-hidden">
          <SidePanelLayout
            :sections="sections.data"
            :doctype="extension.doctype"
            :docname="docname"
            @reload="sections.reload"
          />
        </div>
      </Resizer>
      <Tabs
        v-model="activeTab"
        as="div"
        :tabs="tabs"
        class="flex flex-1 overflow-hidden flex-col [&_[role='tablist']]:gap-7.5 [&_[role='tablist']]:px-5 [&_[role='tablist']::-webkit-scrollbar]:h-0 [&_[role='tablist']]:min-h-[45px] [&>[role='tabpanel']:not([hidden])]:flex [&>[role='tabpanel']:not([hidden])]:grow [&>[data-slot=tab-list]]:overflow-x-auto [&_[data-slot=tab-indicator]]:translate-y-0 [&>[data-slot=tab-panel]]:min-h-0 [&>[data-slot=tab-panel]]:flex-col [&>[data-slot=tab-panel]]:overflow-auto"
      >
        <template #tab-label="{ tab }">{{ __(tab.label) }}</template>
        <template #tab-panel="{ tab }">
          <ExtensionTimeline
            v-if="tab.value === 'activity'"
            :doctype="extension.doctype"
            :docname="docname"
          />
          <ExtensionRelatedList
            v-else-if="tab.extension"
            :extension="tab.extension"
            :docname="docname"
          />
        </template>
      </Tabs>
    </div>
  </template>
  <ErrorPage
    v-else-if="!extension || errorTitle"
    :errorTitle="errorTitle || __('Not found')"
    :errorMessage="errorMessage || __('This module does not exist or you have no access to it.')"
  />
</template>

<script setup>
// Generic record page for DocTypes added by other apps (hook crm_extensions).
// Fields come from the DocType's "Side Panel" CRM Fields Layout (inline editing, autosave).
import ErrorPage from '@/components/ErrorPage.vue'
import Resizer from '@/components/Resizer.vue'
import SidePanelLayout from '@/components/SidePanelLayout.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import CustomActions from '@/components/CustomActions.vue'
import ExtensionTimeline from '@/components/Extensions/ExtensionTimeline.vue'
import ExtensionRelatedList from '@/components/Extensions/ExtensionRelatedList.vue'
import ActivityIcon from '@/components/Icons/ActivityIcon.vue'
import { useDocument } from '@/data/document'
import { globalStore } from '@/stores/global'
import { getSettings } from '@/stores/settings'
import { getMeta } from '@/stores/meta'
import {
  getExtensionBySlug,
  getRelatedExtensionTabs,
  extensionDeskUrl,
  extensionListRoute,
} from '@/stores/extensions'
import { setupCustomizations } from '@/utils'
import { spriteIcon } from '@/utils/spriteIcon'
import {
  Avatar,
  Breadcrumbs,
  Button,
  Dropdown,
  Tabs,
  call,
  createResource,
  toast,
  usePageMeta,
} from 'frappe-ui'
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  doctype: { type: String, required: true }, // route slug
  docname: { type: String, required: true },
})

const router = useRouter()
const { $dialog, $socket } = globalStore()
const { brand } = getSettings()
const extension = getExtensionBySlug(props.doctype)
const doctype = extension?.doctype || ''
// direct links to a record that belongs in Desk
if (extension?.open_in_desk) window.location.replace(extensionDeskUrl(extension, props.docname))
const { doctypeMeta } = getMeta(doctype)
const errorTitle = ref('')
const errorMessage = ref('')
const activeTab = ref('activity')

const { document, permissions, scripts, triggerOnRender } = useDocument(doctype, props.docname)

onMounted(async () => {
  if (document.doc) await triggerOnRender()
})

const title = computed(() => {
  const tf = doctypeMeta.value?.title_field || extension?.title_field || 'name'
  return document.doc?.[tf] || props.docname
})

usePageMeta(() => ({ title: title.value, icon: brand.favicon }))

const breadcrumbs = computed(() => [
  { label: __(extension?.label || doctype), route: extensionListRoute(extension) },
  { label: title.value, route: { name: 'ExtensionRecord', params: { doctype: props.doctype, docname: props.docname } } },
])

const tabs = computed(() => [
  { name: 'Activity', value: 'activity', label: __('Activity'), iconLeft: ActivityIcon },
  // records of other extension DocTypes that link to this one
  ...getRelatedExtensionTabs(doctype).map((t) => ({ ...t, iconLeft: spriteIcon(t.icon) })),
])

const sections = createResource({
  url: 'crm.fcrm.doctype.crm_fields_layout.crm_fields_layout.get_sidepanel_sections',
  cache: ['sidePanelSections', doctype],
  params: { doctype },
  auto: Boolean(doctype),
})

const actions = computed(() => [
  {
    label: __('Open in Desk'),
    icon: 'lucide-external-link',
    onClick: () => window.open(extensionDeskUrl(extension, props.docname), '_blank'),
  },
  ...(permissions.data?.permissions?.delete
    ? [{ label: __('Delete'), icon: 'lucide-trash-2', onClick: remove }]
    : []),
])

function remove() {
  $dialog({
    title: __('Delete {0}', [title.value]),
    message: __('Are you sure you want to delete this record?'),
    actions: [
      {
        label: __('Delete'),
        variant: 'solid',
        theme: 'red',
        onClick: async (close) => {
          await call('frappe.client.delete', { doctype, name: props.docname })
          toast.success(__('Deleted'))
          close()
          router.push(extensionListRoute(extension))
        },
      },
    ],
  })
}

// Form Scripts (CRM Form Script) work on extension DocTypes too
watch(
  () => document.doc,
  async (_doc) => {
    if (scripts.data?.length) {
      const s = await setupCustomizations(scripts.data, {
        doc: _doc,
        $dialog,
        $socket,
        router,
        updateField: document.setValue.submit,
        deleteDoc: remove,
        call,
      })
      document._actions = s.actions || []
    }
  },
  { once: true },
)
</script>
