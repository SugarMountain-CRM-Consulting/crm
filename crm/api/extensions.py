# OLIB-FORK FILE: not part of upstream Frappe CRM. Hooks that let other apps add modules and islands.
# License: AGPL-3.0, like Frappe CRM. See LICENSE.

"""Extension point: other apps add their own DocTypes to the CRM UI.

An app declares in its hooks.py

    crm_extensions = ["my_app.crm.get_crm_extensions"]

where the function returns a list of

    {
        "doctype": "My Payment",          # DocType shown in the CRM
        "label": "Payments",              # sidebar / list label
        "label_singular": "Payment",
        "icon": "wallet",                 # lucide icon name
        "open_in_desk": False,            # optional: open and create records in Desk instead
        "related": [                      # optional: tabs on CRM records
            {"doctype": "CRM Deal", "fieldname": "deal"},
        ],
    }

The CRM then shows each DocType in the sidebar with a generic list page (list / group by / kanban
views via ViewControls) and a generic record page, and adds a tab with the related records to the
record pages of the `related` doctypes. Only DocTypes the user may read are returned.

Any DocType of any installed app works. Use `open_in_desk` for those that need their Desk form, e.g.
submittable documents or item tables with calculations: the CRM has no submit button and doesn't run
Desk's client scripts.
"""

import json
from types import SimpleNamespace

import frappe
from frappe import _
from frappe.model import no_value_fields
from frappe.model.document import get_controller


def get_list_defaults(doctype: str):
	"""Source of the default list columns and kanban card fields for `crm.api.doc.get_data`.

	CRM DocTypes define `default_list_data` (and `default_kanban_settings`) on their controller. DocTypes
	of other apps usually don't, so their defaults come from the meta: title field + "In List View" fields.
	"""
	controller = get_controller(doctype)
	if hasattr(controller, "default_list_data"):
		return controller

	meta = frappe.get_meta(doctype)
	title = meta.title_field or "name"
	fields = [
		df
		for df in meta.fields
		if df.in_list_view and not df.hidden and df.fieldname != title and df.fieldtype not in no_value_fields
	]
	title_label = meta.get_label(title) if title != "name" else "Name"

	def default_list_data():
		columns = [{"label": title_label, "type": "Data", "key": title, "width": "16rem"}]
		for df in fields:
			column = {"label": df.label, "type": df.fieldtype, "key": df.fieldname, "width": "10rem"}
			if df.fieldtype == "Link":
				column["options"] = df.options
			columns.append(column)
		columns.append({"label": "Last Modified", "type": "Datetime", "key": "modified", "width": "8rem"})
		return {"columns": columns, "rows": list(dict.fromkeys(["name", *(c["key"] for c in columns)]))}

	def default_kanban_settings():
		kanban_fields = [df.fieldname for df in fields][:4] or ["modified"]
		return {"title_field": title, "kanban_fields": json.dumps(kanban_fields)}

	return SimpleNamespace(
		default_list_data=default_list_data, default_kanban_settings=default_kanban_settings
	)


@frappe.whitelist()
def get_timeline(doctype: str, name: str) -> list[dict]:
	"""Activity of any record (comments, emails, field changes, attachments) in the shape of
	@framework/ui's ActivityTimeline. Used by the generic record page of extension DocTypes."""
	from frappe.desk.form.load import get_docinfo

	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	get_docinfo(doc)
	info = frappe.response.pop("docinfo", None) or {}
	meta = frappe.get_meta(doctype)
	users = {}

	def author(email):
		if email not in users:
			full_name = frappe.db.get_value("User", email, "full_name") if email else None
			users[email] = {"email": email, "name": email, "fullname": full_name or email}
		return users[email]

	acts = [
		{
			"type": "log",
			"key": "created",
			"timestamp": str(doc.creation),
			"author": author(doc.owner),
			"data": {"name": "created", "subtype": "created", "text": _("created this record")},
		}
	]
	for c in info.get("comments") or []:
		acts.append(
			{
				"type": "comment",
				"key": f"comment-{c.name}",
				"timestamp": str(c.creation),
				"author": author(c.owner),
				"data": {"name": c.name, "content": c.content or ""},
			}
		)
	for e in info.get("communications") or []:
		acts.append(
			{
				"type": "email",
				"key": f"email-{e.name}",
				"timestamp": str(e.communication_date or e.creation),
				"author": {"email": e.sender, "fullname": e.sender_full_name or e.sender, "name": e.sender},
				"data": {
					"name": e.name,
					"subject": e.subject,
					"sender": e.sender,
					"to": e.recipients,
					"cc": e.cc,
					"content": e.content or "",
				},
			}
		)
	for v in info.get("versions") or []:
		try:
			data = json.loads(v.data)
		except Exception:
			continue
		for fieldname, old, new in data.get("changed") or []:
			df = meta.get_field(fieldname)
			if not df:
				continue
			acts.append(
				{
					"type": "version",
					"key": f"version-{v.name}-{fieldname}",
					"timestamp": str(v.creation),
					"author": author(v.owner),
					"data": {
						"type": "diff",
						"fieldname": fieldname,
						"prefix": _(df.label),
						"from": "" if old is None else str(old),
						"to": "" if new is None else str(new),
						"timestamp": str(v.creation),
					},
				}
			)
	for a in info.get("attachment_logs") or []:
		acts.append(
			{
				"type": "log",
				"key": f"attachment-{a.name}",
				"timestamp": str(a.creation),
				"author": author(a.owner),
				"data": {"name": a.name, "subtype": "info", "text": frappe.utils.strip_html(a.content or "")},
			}
		)
	acts.sort(key=lambda a: a["timestamp"])
	return acts


def get_record_islands() -> list[dict]:
	"""Island tabs on CRM record pages, from the hook `crm_record_islands`:

	    crm_record_islands = ["my_app.crm.get_record_islands"]
	    # returns [{"doctype": "CRM Deal", "label": "Related", "icon": "layers", "island": "my_app.related"}]

	The island (built with @framework/ui's buildIslands) receives
	{doctype, docname, doc, is_new, read_only, onOpen, onCreate}; the same island can run in Desk as a
	"Vue Component" field. Only islands registered on this site are returned.
	"""
	from frappe.utils.island import get_ui_islands

	available = set(get_ui_islands())
	result = []
	for method in frappe.get_hooks("crm_record_islands") or []:
		try:
			items = frappe.get_attr(method)() or []
		except Exception:
			frappe.log_error(title=f"CRM record islands {method} failed")
			continue
		for item in items:
			if not item.get("doctype") or item.get("island") not in available:
				continue
			result.append(
				{
					"doctype": item["doctype"],
					"label": item.get("label") or item["island"],
					"icon": item.get("icon") or "layers",
					"island": item["island"],
				}
			)
	return result


def get_navigation() -> list[dict]:
	"""Order and visibility of the sidebar entries, from the hook `crm_navigation`:

	    crm_navigation = ["my_app.crm.get_navigation"]
	    # returns, in menu order, [{"doctype": "CRM Deal"}, {"doctype": "FCRM Note", "hidden": True}]

	It covers the CRM's own DocTypes and those from `crm_extensions`. DocTypes that are not listed come last, Home and
	Dashboard always first. It only changes the menu, not what users may open: that is up to permissions.
	"""
	result = []
	seen = set()
	for method in frappe.get_hooks("crm_navigation") or []:
		try:
			items = frappe.get_attr(method)() or []
		except Exception:
			frappe.log_error(title=f"CRM navigation {method} failed")
			continue
		for item in items:
			doctype = item.get("doctype")
			if doctype and doctype not in seen:
				seen.add(doctype)
				result.append({"doctype": doctype, "hidden": bool(item.get("hidden"))})
	return result


def get_extensions() -> list[dict]:
	result = []
	seen = set()
	for method in frappe.get_hooks("crm_extensions") or []:
		try:
			items = frappe.get_attr(method)() or []
		except Exception:
			frappe.log_error(title=f"CRM extension {method} failed")
			continue
		for item in items:
			doctype = item.get("doctype")
			if not doctype or doctype in seen or not frappe.db.exists("DocType", doctype):
				continue
			if not frappe.has_permission(doctype, "read"):
				continue
			meta = frappe.get_meta(doctype)
			if meta.istable or meta.issingle:
				continue
			seen.add(doctype)
			result.append(
				{
					"doctype": doctype,
					"slug": frappe.scrub(doctype).replace("_", "-"),
					"label": item.get("label") or doctype,
					"label_singular": item.get("label_singular") or item.get("label") or doctype,
					"icon": item.get("icon") or "box",
					"title_field": meta.title_field or "name",
					"open_in_desk": bool(item.get("open_in_desk")),
					"can_create": bool(frappe.has_permission(doctype, "create")),
					"related": [
						r for r in item.get("related") or [] if r.get("doctype") and meta.has_field(r.get("fieldname"))
					],
				}
			)
	return result
