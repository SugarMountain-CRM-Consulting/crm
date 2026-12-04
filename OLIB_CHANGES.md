<!-- OLIB-FORK FILE: not part of upstream Frappe CRM. Rules and list of all fork changes. -->
# Changes compared to Frappe CRM

This is a thin fork of [frappe/crm](https://github.com/frappe/crm), licensed under the AGPL like the original.
Branch `olib-16` is upstream's `version-16` plus the changes below.

## Find the changes
```bash
git grep -n OLIB-FORK                     # every change
git grep -l "OLIB-FORK FILE"              # files that exist only in the fork
python3 scripts/check_fork_markers.py     # is everything marked and listed here?
```

## Principle: every change is marked
| Case | Marker |
|---|---|
| File exists only in the fork | in the first lines: `OLIB-FORK FILE: not part of upstream Frappe CRM. <purpose>` |
| Added block in an upstream file | `OLIB-FORK BEGIN: <reason>` before it, `OLIB-FORK END` after it |
| One added line | `OLIB-FORK: <reason>` in the line above |
| Replaced upstream code | same markers, plus `was: <original code>` |

Use the comment style of the language. Vue allows no comments inside a tag, so put the whole element into a block.

```python
# OLIB-FORK: defaults also for DocTypes without default_list_data; was: _list = get_controller(doctype)
_list = get_list_defaults(doctype)
```
```vue
<!-- OLIB-FORK BEGIN: not for tabs of other apps. was: v-if="!rows.length" -->
<EmptyState v-if="!tab.extension && !tab.island && !rows.length" />
<!-- OLIB-FORK END -->
```

## Where a change belongs
Use the first level that gives a good result:
1. Configuration (custom fields, CRM Fields Layout, Form Scripts), in `xrm` or the customer app.
2. Own screens as islands or extension modules (hooks `crm_record_islands`, `crm_extensions`), in `xrm` or the customer app.
3. A new generic extension point here. Nothing specific to XRM or a customer.
4. A change to a CRM screen here: new code in new files, only a few lines in the upstream file, one commit per change.

A module can be any DocType, also one of ERPNext or another app. If it needs its Desk form (submit, item tables,
calculations), set `open_in_desk` in `crm_extensions`: list and tabs stay in the CRM, records open in Desk.
All options are described in `crm/api/extensions.py`.

The hook `crm_navigation` sorts and hides sidebar entries, also the CRM's own. It only changes the menu, not permissions.

Also:
- Keep the original name: the app and the repository stay `crm`, the product stays "Frappe CRM".
- Keep Frappe CRM's own terms (Deal, Organization …). Don't rename its objects.
- Keep the `frappe-ui` version that upstream uses.

## Changed upstream files
| File | Why | How to check |
|---|---|---|
| `README.md` | note that this is a fork | – |
| `AGENTS.md` | fork rules for coding agents | – |
| `crm/www/crm.py` | adds modules, islands and the order of the sidebar to the boot data | modules appear in the sidebar |
| `crm/api/doc.py` | default columns for DocTypes without `default_list_data` | list, group by and kanban of a module show data |
| `crm/fcrm/doctype/crm_view_settings/crm_view_settings.py` | the same defaults when a view is saved | filter a module's list: the columns stay, also after a reload |
| `frontend/src/router.js` | routes `/m/:doctype` for the generic pages | open a module and a record |
| `frontend/src/utils/navigation.js` | sidebar entries of modules, order and hidden entries | modules appear in the sidebar, a hidden standard entry doesn't |
| `frontend/src/components/Layouts/AppSidebar.vue` | shows these entries, saved views of modules | entry is highlighted, pinned view opens |
| `frontend/src/components/CommandPalette/useCRMCommands.js` | "Navigate" has the same entries as the sidebar | Ctrl+K lists the modules |
| `frontend/src/components/ViewControls.vue` | browser title of module lists | the browser tab of a module shows e.g. "Payments - List" |
| `frontend/src/components/ViewBreadcrumbs.vue` | label and route parameters for the generic pages | breadcrumb on a module list |
| `frontend/src/components/Activities/Activities.vue` | content of module and island tabs | open the tab on a lead and a deal |
| `frontend/src/pages/Lead.vue` | module and island tabs | tab on a lead |
| `frontend/src/pages/Deal.vue` | module and island tabs | tab on a deal |
| `frontend/src/pages/Contact.vue` | module and island tabs | tab on a contact |
| `frontend/src/pages/Organization.vue` | module and island tabs | tab on an organization |

## Files that exist only in the fork
| File | Purpose |
|---|---|
| `crm/api/extensions.py` | the hooks, list defaults, timeline |
| `crm/tests/test_extensions.py` | tests for it |
| `frontend/src/stores/extensions.js` | modules, islands and the order of the sidebar from the boot data |
| `frontend/tests/unit/sidebarItems.test.js` | tests for the sidebar entries |
| `frontend/src/pages/ExtensionList.vue` | generic list page |
| `frontend/src/pages/ExtensionRecord.vue` | generic record page |
| `frontend/src/components/ListViews/ExtensionListView.vue` | generic list |
| `frontend/src/components/Extensions/ExtensionRelatedList.vue` | tab with related records |
| `frontend/src/components/Extensions/ExtensionTimeline.vue` | timeline of a module record |
| `frontend/src/components/Extensions/RecordIsland.vue` | shows an island as a tab |
| `scripts/check_fork_markers.py` | checks the markers and these lists |
| `OLIB_CHANGES.md` | this file |
| `CLAUDE.md` | points Claude Code to `AGENTS.md` (listed in upstream's `.gitignore`, so it was added with `git add -f`) |

## Upstream is building the same: plan to drop parts of this fork
**Versions:** since November 2026, Frappe CRM's version follows Frappe's. 1.x ended with v1.92 (`main` gets no more updates), now there are v15.x (`version-15`) and v16.x (`version-16`). `develop` is for Frappe's `develop`, its version `2.0.0-dev` is only a leftover.

**Any DocType in the CRM** ([plan, frappe/crm#3631](https://github.com/frappe/crm/issues/3631)) is merged to `develop`, checked on 2026-12-04:

| Upstream | Replaces here |
|---|---|
| menu on Frappe's DocTypes `Sidebar` / `Custom Sidebar`, with a "Customize sidebar" dialog, for everyone and per user ([#3679](https://github.com/frappe/crm/pull/3679)) | `crm_navigation` |
| list and record pages for any DocType at `/crm/<slug>` ([#3708](https://github.com/frappe/crm/pull/3708), [#3706](https://github.com/frappe/crm/pull/3706)) | `ExtensionList.vue`, `ExtensionRecord.vue`, the routes `/m/…` |
| links, Ctrl+K and phone width for any DocType ([#3709](https://github.com/frappe/crm/pull/3709), [#3776](https://github.com/frappe/crm/pull/3776), [#3735](https://github.com/frappe/crm/pull/3735)) | gaps we have today |
| Organization and Contact on these pages. Lead and Deal stay as they are for now | our changes in `Organization.vue` and `Contact.vue`. The module tabs on leads and deals are probably still needed |

**It may come to version 16:** these PRs have the label `to-be-backported`. No backport of them to `version-16-hotfix` was open yet, and there is no date.

**Tested on 2026-12-04** with upstream's `develop` (5a93a63), unchanged:
- **It doesn't run on Frappe 16.63.1.** The build needs parts of `@framework/ui` (side panel, field actions), and the server needs `frappe.whitelist(rate_limit=...)`. Both are only in Frappe's `develop`. Picking single PRs onto version 16 conflicts almost everywhere.
- **With Frappe's `develop` it runs,** and `xrm` and `bhms_customizations` install without changes. BHMS Payment has a menu entry, a list and a record page without our fork. Hiding and sorting menu entries works.
- **Related records** show under Connections on the generic pages. A tab needs a CRM Form Script with `linkedList`. This works on organizations (tested), **but not on deals**: `mergeFormTabs` skips such tabs on the hand-built deal and lead pages.
- **Scripts still change:** class scripts became deprecated on 2026-12-02 in favour of page scripts (`export default { ... }`).

**When the backport arrives:** CRM Module entries become rows of Frappe's `Custom Sidebar` (menu) and page scripts (tabs). DocTypes, Link fields and data stay as they are. Of our fork, probably only the module tabs on leads and deals remain.

Until then:
- No larger features for menu, lists or record pages in this fork.
- Before every upstream merge, check whether the release contains these changes. If so, replace our parts instead of merging both.
- Don't merge `develop` into `olib-16`.

## Update to a new upstream release
About once a month, sooner for security fixes. Merge, don't rebase: installed benches pull `olib-16`.
Remotes: `frappe` = frappe/crm, `upstream` = our repository (`bench update` pulls from `upstream`).

```bash
git fetch frappe --tags
git switch olib-16
git merge v16.x.y
python3 scripts/check_fork_markers.py
cd frontend && yarn install && yarn test:run && yarn build
```

In a merge conflict, the markers show which side is ours. If upstream changed code that a `was:` comment quotes,
update the comment too.

Then run the server tests on a **separate test site**, because they create many records:
`bench --site <test site> run-tests --app crm --module crm.tests.test_extensions`.
Go through "How to check" above in the browser, then push.
