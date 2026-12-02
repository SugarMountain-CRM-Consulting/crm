# Changes compared to Frappe CRM

This is a thin fork of [frappe/crm](https://github.com/frappe/crm), licensed under the AGPL like the original.
Branch `olib-16` is upstream's `version-16` plus the changes below.

## Rules
Use the first level that gives a good result:
1. Configuration (custom fields, CRM Fields Layout, Form Scripts, translations), in `olib_crm` or the customer app.
2. Own screens as islands or extension modules (hooks `crm_record_islands`, `crm_extensions`), in `olib_crm` or the customer app.
3. A new generic extension point here. Nothing specific to olib or a customer.
4. A change to a CRM screen here: new code in new files, only a few lines in the upstream file, one commit per change, listed below.

Keep the `frappe-ui` version that upstream uses.

## Changed upstream files
| File | Why | How to check |
|---|---|---|
| `crm/www/crm.py` | adds extensions and islands to the boot data | modules appear in the sidebar |
| `crm/api/doc.py` | default columns for DocTypes without `default_list_data` | list, group by and kanban of a module show data |
| `frontend/src/router.js` | routes `/m/:doctype` for the generic pages | open a module and a record |
| `frontend/src/utils/navigation.js`, `components/Layouts/AppSidebar.vue` | sidebar entries, saved views of modules | entry is highlighted, pinned view opens |
| `frontend/src/components/ViewBreadcrumbs.vue` | label and route parameters for the generic pages | breadcrumb on a module list |
| `frontend/src/components/Activities/Activities.vue`, `pages/Lead.vue`, `Deal.vue` | module and island tabs | tab on a lead and a deal |
| `frontend/src/pages/Contact.vue`, `Organization.vue` | module and island tabs | tab on a contact and an organization |

## New files
- `crm/api/extensions.py`, `crm/tests/test_extensions.py`
- `frontend/src/stores/extensions.js`
- `frontend/src/components/Extensions/`, `frontend/src/components/ListViews/ExtensionListView.vue`
- `frontend/src/pages/ExtensionList.vue`, `frontend/src/pages/ExtensionRecord.vue`

## Update to a new upstream release
About once a month, sooner for security fixes. Merge, don't rebase: installed benches pull `olib-16`.
Remotes: `frappe` = frappe/crm, `upstream` = our repository (`bench update` pulls from `upstream`).

```bash
git fetch frappe --tags
git switch olib-16
git merge v16.x.y
cd frontend && yarn install && yarn test:run && yarn build
```

Then run the server tests on a **separate test site**, because they create many records:
`bench --site <test site> run-tests --app crm --module crm.tests.test_extensions`.
Go through "How to check" above in the browser, then push.
