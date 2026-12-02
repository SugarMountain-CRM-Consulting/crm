<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Shows an island of another app as a tab. -->
<template>
  <div class="px-3 py-4 sm:px-10">
    <Island
      :name="island"
      :context="{ user, locale, navigate }"
      :doctype="doctype"
      :docname="docname"
      :doc="doc"
      :is_new="false"
      :read_only="readOnly"
      :onOpen="open"
      :onCreate="create"
      @error="(e) => (error = e?.message || String(e))"
    />
    <ErrorMessage v-if="error" class="mt-2" :message="error" />
  </div>
</template>

<script setup>
// Host for an island another app adds to a CRM record page (hook crm_record_islands).
// The same island can run in Desk as a "Vue Component" field.
import Island from '@framework/ui/island/Island.vue'
import { sessionStore } from '@/stores/session'
import { getExtensionByDoctype, extensionRecordRoute } from '@/stores/extensions'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { ErrorMessage } from 'frappe-ui'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

defineProps({
  island: { type: String, required: true },
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
  doc: { type: Object, default: () => ({}) },
  readOnly: { type: Boolean, default: false },
})

const router = useRouter()
const { user } = sessionStore()
const { showModal } = useDoctypeModal()
const locale = window.frappe?.boot?.lang || document.documentElement.lang || 'en'
const error = ref('')

// CRM pages for the CRM's own doctypes; DocTypes added via crm_extensions use the generic page
const CRM_ROUTES = {
  'CRM Lead': (name) => ({ name: 'Lead', params: { leadId: name } }),
  'CRM Deal': (name) => ({ name: 'Deal', params: { dealId: name } }),
  'CRM Organization': (name) => ({ name: 'Organization', params: { organizationId: name } }),
  Contact: (name) => ({ name: 'Contact', params: { contactId: name } }),
}

function open({ doctype, name }) {
  if (CRM_ROUTES[doctype]) return router.push(CRM_ROUTES[doctype](name))
  const ext = getExtensionByDoctype(doctype)
  if (ext) return router.push(extensionRecordRoute(ext, name))
  window.open(`/app/${doctype.toLowerCase().replace(/ /g, '-')}/${encodeURIComponent(name)}`, '_blank')
}

// islands navigate with Desk routes ("Form/<DocType>/<name>"); map them onto CRM pages
function navigate(route) {
  const parts = String(route).replace(/^\/?(app\/)?/, '').split('/')
  if (parts[0] === 'Form' && parts.length >= 3) {
    return open({ doctype: parts[1], name: decodeURIComponent(parts.slice(2).join('/')) })
  }
  window.open(`/app/${route}`, '_blank')
}

function create({ doctype, values, reload }) {
  showModal({
    doctype,
    defaults: values,
    callbacks: { afterInsert: () => reload?.() },
  })
}
</script>
