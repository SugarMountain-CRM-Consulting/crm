import ContactsIcon from '@/components/Icons/ContactsIcon.vue'
import DealsIcon from '@/components/Icons/DealsIcon.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import OrganizationsIcon from '@/components/Icons/OrganizationsIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import TaskIcon from '@/components/Icons/TaskIcon.vue'
import LucideHouse from '~icons/lucide/house'
import LucideLayoutDashboard from '~icons/lucide/layout-dashboard'
import router from '@/router'
// OLIB-FORK BEGIN: sidebar entries of other apps
import { spriteIcon } from '@/utils/spriteIcon'
import {
  getExtensions,
  getNavigationOrder,
  extensionListRoute,
} from '@/stores/extensions'
// OLIB-FORK END

export const navigationItems = [
  { label: 'Home', icon: LucideHouse, route: 'Home', desktopOnly: true },
  {
    label: 'Dashboard',
    icon: LucideLayoutDashboard,
    route: 'Dashboard',
    desktopOnly: true,
  },
  { label: 'Leads', icon: LeadsIcon, route: 'Leads' },
  { label: 'Deals', icon: DealsIcon, route: 'Deals' },
  { label: 'Contacts', icon: ContactsIcon, route: 'Contacts' },
  { label: 'Organizations', icon: OrganizationsIcon, route: 'Organizations' },
  { label: 'Notes', icon: NoteIcon, route: 'Notes' },
  { label: 'Tasks', icon: TaskIcon, route: 'Tasks' },
  { label: 'Call Logs', icon: PhoneIcon, route: 'Call Logs' },
]

// OLIB-FORK BEGIN: one sidebar from the CRM's own pages and DocTypes of other apps (hooks crm_extensions, crm_navigation)
const PAGE_DOCTYPES = {
  Leads: 'CRM Lead',
  Deals: 'CRM Deal',
  Contacts: 'Contact',
  Organizations: 'CRM Organization',
  Notes: 'FCRM Note',
  Tasks: 'CRM Task',
  'Call Logs': 'CRM Call Log',
}

/** Sidebar entries in the order of `crm_navigation`, without hidden ones. Home and Dashboard stay first. */
export function getSidebarItems({ mobile = false } = {}) {
  const items = [
    ...getNavigationItems({ mobile }).map((item) => ({
      label: item.label,
      icon: item.icon,
      key: item.route,
      to: { name: item.route },
      doctype: PAGE_DOCTYPES[item.route],
    })),
    ...getExtensions().map((ext) => ({
      label: ext.label,
      icon: spriteIcon(ext.icon),
      key: `ext:${ext.slug}`,
      to: extensionListRoute(ext),
      doctype: ext.doctype,
    })),
  ]

  const order = getNavigationOrder()
  const hidden = new Set(order.filter((o) => o.hidden).map((o) => o.doctype))
  const positions = new Map(order.map((o, index) => [o.doctype, index]))
  const rank = (item) =>
    item.doctype ? (positions.get(item.doctype) ?? order.length) : -1

  return items
    .filter((item) => !hidden.has(item.doctype))
    .sort((a, b) => rank(a) - rank(b))
}
// OLIB-FORK END

export function getNavigationItems({ mobile = false } = {}) {
  return navigationItems.filter(
    (item) => router.hasRoute(item.route) && (!mobile || !item.desktopOnly),
  )
}
