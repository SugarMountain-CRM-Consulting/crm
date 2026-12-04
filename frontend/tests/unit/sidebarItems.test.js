// OLIB-FORK FILE: not part of upstream Frappe CRM. Tests for getSidebarItems in src/utils/navigation.js.
import { getSidebarItems } from '@/utils/navigation'

const payments = { doctype: 'My Payment', slug: 'my-payment', label: 'Payments', icon: 'wallet' }
const labels = (options) => getSidebarItems(options).map((item) => item.label)

describe('getSidebarItems', () => {
  beforeEach(() => {
    window.crm_extensions = [payments]
  })

  afterEach(() => {
    delete window.crm_extensions
    delete window.crm_navigation
  })

  it('keeps the original menu without the hook, modules last', () => {
    expect(labels()).toEqual([
      'Home',
      'Dashboard',
      'Leads',
      'Deals',
      'Contacts',
      'Organizations',
      'Notes',
      'Tasks',
      'Call Logs',
      'Payments',
    ])
  })

  it('sorts and hides entries, unlisted ones come last', () => {
    window.crm_navigation = [
      { doctype: 'CRM Deal' },
      { doctype: 'My Payment' },
      { doctype: 'FCRM Note', hidden: true },
      { doctype: 'CRM Lead' },
    ]

    expect(labels()).toEqual([
      'Home',
      'Dashboard',
      'Deals',
      'Payments',
      'Leads',
      'Contacts',
      'Organizations',
      'Tasks',
      'Call Logs',
    ])
    expect(labels({ mobile: true })[0]).toBe('Deals')
  })

  it('gives every entry a unique key and a route', () => {
    const items = getSidebarItems()
    expect(new Set(items.map((item) => item.key)).size).toBe(items.length)
    expect(items.at(-1).to).toEqual({ name: 'ExtensionList', params: { doctype: 'my-payment' } })
  })
})
