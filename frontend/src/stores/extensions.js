// OLIB-FORK FILE: not part of upstream Frappe CRM. Modules and islands from the boot data.
// DocTypes other apps add to the CRM UI (hook `crm_extensions`, see crm/api/extensions.py).
// Sent with the page boot as `window.crm_extensions`.

export function getExtensions() {
  return Array.isArray(window.crm_extensions) ? window.crm_extensions : []
}

/** Order and visibility of the sidebar entries (hook `crm_navigation`). */
export function getNavigationOrder() {
  return Array.isArray(window.crm_navigation) ? window.crm_navigation : []
}

export function getExtensionBySlug(slug) {
  return getExtensions().find((e) => e.slug === slug)
}

export function getExtensionByDoctype(doctype) {
  return getExtensions().find((e) => e.doctype === doctype)
}

/** Related-record tabs for a CRM record page of `doctype`, e.g. 'CRM Deal'. */
export function getRelatedExtensionTabs(doctype) {
  const tabs = []
  for (const ext of getExtensions()) {
    for (const rel of ext.related || []) {
      if (rel.doctype !== doctype) continue
      tabs.push({
        name: ext.label,
        value: `ext-${ext.slug}-${rel.fieldname}`,
        label: ext.label,
        icon: ext.icon,
        extension: { ...ext, fieldname: rel.fieldname },
      })
    }
  }
  return tabs
}

/** Island tabs other apps add to CRM record pages (hook `crm_record_islands`). */
export function getRecordIslandTabs(doctype) {
  const islands = Array.isArray(window.crm_record_islands)
    ? window.crm_record_islands
    : []
  return islands
    .filter((i) => i.doctype === doctype)
    .map((i) => ({
      name: i.label,
      value: `island-${i.island}`,
      label: i.label,
      icon: i.icon,
      island: i.island,
    }))
}

export function extensionListRoute(ext) {
  return { name: 'ExtensionList', params: { doctype: ext.slug } }
}

export function extensionRecordRoute(ext, name) {
  return { name: 'ExtensionRecord', params: { doctype: ext.slug, docname: name } }
}

/** Desk address of a record, or of a new record with `defaults` filled in. */
export function extensionDeskUrl(ext, name, defaults = {}) {
  if (name) return `/app/${ext.slug}/${encodeURIComponent(name)}`
  const query = new URLSearchParams(defaults).toString()
  return `/app/${ext.slug}/new${query ? `?${query}` : ''}`
}

/** How a list or kanban opens a record: a route in the CRM, or Desk for `open_in_desk`. */
export function extensionRowOptions(ext, getRoute = (row) => extensionRecordRoute(ext, row.name)) {
  return ext.open_in_desk
    ? { getRoute: null, onClick: (row) => window.open(extensionDeskUrl(ext, row.name), '_blank') }
    : { getRoute, onClick: null }
}
