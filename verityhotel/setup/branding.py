import frappe

VERITYPOS_TRANSLATIONS = {
	"POS Next": "VerityPOS",
	"POSNext": "VerityPOS",
	"POS NEXT": "VerityPOS",
	"POS Next Settings": "VerityPOS Settings",
	"POS Next Workspace": "VerityPOS",
	"POS Next Dashboard": "VerityPOS Dashboard",
}


def ensure_veritypos_branding():
	"""Idempotently apply VerityPOS frontend branding without altering internal pos_next identifiers."""
	if "pos_next" not in frappe.get_installed_apps():
		return

	if frappe.db.exists("Workspace", "POSNext"):
		if not frappe.db.exists("Workspace", "VerityPOS"):
			frappe.rename_doc("Workspace", "POSNext", "VerityPOS", force=True)
		else:
			frappe.delete_doc("Workspace", "POSNext", force=True, ignore_permissions=True)

	if frappe.db.exists("Workspace", "VerityPOS"):
		ws = frappe.get_doc("Workspace", "VerityPOS")
		changed = False
		if ws.is_hidden:
			ws.is_hidden = 0
			changed = True
		if not ws.public:
			ws.public = 1
			changed = True
		if ws.icon != "retail":
			ws.icon = "retail"
			changed = True
		if ws.sequence_id != 5.0:
			ws.sequence_id = 5.0
			changed = True
		if ws.label != "VerityPOS":
			ws.label = "VerityPOS"
			changed = True
		if ws.title != "VerityPOS":
			ws.title = "VerityPOS"
			changed = True
		if ws.content and ">POSNext<" in ws.content:
			ws.content = ws.content.replace(">POSNext<", ">VerityPOS<")
			changed = True
		if ws.content and ">POS Next<" in ws.content:
			ws.content = ws.content.replace(">POS Next<", ">VerityPOS<")
			changed = True
		if changed:
			ws.save(ignore_permissions=True)

	for source_text, translated_text in VERITYPOS_TRANSLATIONS.items():
		existing = frappe.db.get_value(
			"Translation",
			{"source_text": source_text, "language": "en"},
			"name",
		)
		if existing:
			if frappe.db.get_value("Translation", existing, "translated_text") != translated_text:
				frappe.db.set_value("Translation", existing, "translated_text", translated_text)
		else:
			frappe.get_doc(
				{
					"doctype": "Translation",
					"language": "en",
					"source_text": source_text,
					"translated_text": translated_text,
				}
			).insert(ignore_permissions=True)

	frappe.clear_cache(doctype="Workspace")
	frappe.clear_cache(doctype="Translation")
