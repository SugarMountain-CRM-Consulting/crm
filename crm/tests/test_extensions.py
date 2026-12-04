# OLIB-FORK FILE: not part of upstream Frappe CRM. Tests for crm/api/extensions.py.
from unittest.mock import patch

import frappe

from crm.api.doc import get_data
from crm.api.extensions import get_extensions, get_navigation, get_record_islands, get_timeline
from crm.fcrm.doctype.crm_view_settings.crm_view_settings import create_or_update_standard_view
from crm.tests import CRMTestCase

MODULE = "crm.tests.test_extensions"


def patch_hook(name, functions):
	"""Replace one hook only; everything else in Frappe keeps its real hooks."""
	original = frappe.get_hooks
	paths = [f"{MODULE}.{f}" for f in functions]

	def get_hooks(hook=None, *args, **kwargs):
		return paths if hook == name else original(hook, *args, **kwargs)

	return patch("frappe.get_hooks", side_effect=get_hooks)


def note_extension():
	return [
		{
			"doctype": "FCRM Note",
			"label": "Notes",
			"related": [
				{"doctype": "CRM Lead", "fieldname": "reference_docname"},
				{"doctype": "CRM Deal", "fieldname": "does_not_exist"},
			],
		}
	]


def desk_extension():
	return [{"doctype": "ToDo", "label": "ToDos", "open_in_desk": True}]


def single_and_child_extension():
	return [{"doctype": "FCRM Settings", "label": "Single"}, {"doctype": "CRM Products", "label": "Child table"}]


def unknown_extension():
	return [{"doctype": "Does Not Exist", "label": "Nothing"}]


def broken_extension():
	raise ValueError("broken extension")


def navigation():
	return [{"doctype": "CRM Deal"}, {"doctype": "FCRM Note", "hidden": 1}, {"doctype": "CRM Deal", "hidden": 1}, {}]


def islands():
	return [
		{"doctype": "CRM Deal", "label": "Known", "island": "test.known"},
		{"doctype": "CRM Deal", "label": "Unknown", "island": "test.unknown"},
	]


class TestExtensions(CRMTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.user = (
			frappe.get_doc(
				{
					"doctype": "User",
					"email": f"ext-{frappe.generate_hash(length=8)}@example.com",
					"first_name": "No CRM Access",
					"send_welcome_email": 0,
				}
			)
			.insert(ignore_permissions=True)
			.name
		)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def extensions(self, *functions):
		with patch_hook("crm_extensions", functions):
			return get_extensions()

	def test_returns_declared_doctype_with_valid_relations_only(self):
		(ext,) = self.extensions("note_extension")

		self.assertEqual(ext["doctype"], "FCRM Note")
		self.assertEqual(ext["slug"], "fcrm-note")
		self.assertEqual([r["doctype"] for r in ext["related"]], ["CRM Lead"])

	def test_hides_doctypes_the_user_cannot_read(self):
		frappe.set_user(self.user)

		self.assertEqual(self.extensions("note_extension"), [])

	def test_open_in_desk_and_create_permission(self):
		(note,) = self.extensions("note_extension")
		(todo,) = self.extensions("desk_extension")
		self.assertEqual((note["open_in_desk"], note["can_create"]), (False, True))
		self.assertTrue(todo["open_in_desk"])

		original = frappe.has_permission
		with patch(
			"frappe.has_permission",
			side_effect=lambda doctype, ptype="read", *a, **kw: ptype != "create" and original(doctype, ptype, *a, **kw),
		):
			(todo,) = self.extensions("desk_extension")
		self.assertFalse(todo["can_create"])

	def test_single_and_child_doctypes_are_skipped(self):
		self.assertEqual(self.extensions("single_and_child_extension"), [])

	def test_unknown_doctype_and_broken_hook_do_not_affect_others(self):
		with patch("crm.api.extensions.frappe.log_error") as log_error:
			result = self.extensions("broken_extension", "unknown_extension", "note_extension")

		self.assertEqual([e["doctype"] for e in result], ["FCRM Note"])
		log_error.assert_called_once()

	def test_navigation_keeps_order_and_survives_a_broken_hook(self):
		with (
			patch_hook("crm_navigation", ["broken_extension", "navigation"]),
			patch("crm.api.extensions.frappe.log_error") as log_error,
		):
			result = get_navigation()

		self.assertEqual(
			result, [{"doctype": "CRM Deal", "hidden": False}, {"doctype": "FCRM Note", "hidden": True}]
		)
		log_error.assert_called_once()

	def test_only_registered_islands_are_returned(self):
		with (
			patch_hook("crm_record_islands", ["islands"]),
			patch("frappe.utils.island.get_ui_islands", return_value=["test.known"]),
		):
			result = get_record_islands()

		self.assertEqual([i["island"] for i in result], ["test.known"])

	def test_timeline_requires_read_permission(self):
		lead = frappe.get_doc({"doctype": "CRM Lead", "first_name": "Timeline"}).insert()
		self.assertEqual(get_timeline("CRM Lead", lead.name)[0]["key"], "created")

		frappe.set_user(self.user)
		with self.assertRaises(frappe.PermissionError):
			get_timeline("CRM Lead", lead.name)

	def test_list_and_kanban_work_without_controller_defaults(self):
		# ToDo is a plain DocType: its controller has no default_list_data
		todo = frappe.get_doc({"doctype": "ToDo", "description": "Extension list"}).insert()
		args = {"doctype": "ToDo", "filters": {"name": todo.name}, "order_by": "modified desc"}

		for view_type in ("list", "group_by"):
			result = get_data(**args, view={"view_type": view_type, "group_by_field": "status"})
			self.assertEqual([d["name"] for d in result["data"]], [todo.name])
			self.assertIn("status", [c["key"] for c in result["columns"]])

		result = get_data(**args, view={"view_type": "kanban"}, column_field="status")
		self.assertEqual(result["title_field"], frappe.get_meta("ToDo").title_field or "name")
		self.assertNotEqual(result["kanban_fields"], ["name"])

	def test_saved_view_keeps_columns_without_controller_defaults(self):
		todo = frappe.get_doc({"doctype": "ToDo", "description": "Saved view"}).insert()
		args = {"doctype": "ToDo", "filters": {"name": todo.name}, "order_by": "modified desc"}
		before = [c["key"] for c in get_data(**args, view={"view_type": "list"})["columns"]]

		# what the CRM does when a user filters the list: it saves the view without columns
		create_or_update_standard_view({"doctype": "ToDo", "type": "list", "filters": {"status": "Open"}})

		result = get_data(**args, view={"view_type": "list"})
		self.assertEqual([c["key"] for c in result["columns"]], before)
		self.assertEqual(result["data"][0]["name"], todo.name)
