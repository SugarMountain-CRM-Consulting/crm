# OLIB-FORK FILE: not part of upstream Frappe CRM. Tests for crm/api/extensions.py.
from unittest.mock import patch

import frappe

from crm.api.doc import get_data
from crm.api.extensions import get_extensions, get_record_islands, get_timeline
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


def unknown_extension():
	return [{"doctype": "Does Not Exist", "label": "Nothing"}]


def broken_extension():
	raise ValueError("broken extension")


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

	def test_unknown_doctype_and_broken_hook_do_not_affect_others(self):
		with patch("crm.api.extensions.frappe.log_error") as log_error:
			result = self.extensions("broken_extension", "unknown_extension", "note_extension")

		self.assertEqual([e["doctype"] for e in result], ["FCRM Note"])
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
