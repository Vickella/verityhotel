frappe.ui.form.on("Hospitality Property", {
  company(frm) {
    if (frm.doc.company && !frm.doc.currency) {
      frappe.db.get_value("Company", frm.doc.company, "default_currency", (r) => {
        if (r && r.default_currency) frm.set_value("currency", r.default_currency);
      });
    }
  },

  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("Rooms"), () => {
      frappe.set_route("List", "Hotel Room", { property: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Room Types & Rates"), () => {
      frappe.set_route("List", "Room Type", { property: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Restaurant Outlets"), () => {
      frappe.set_route("List", "Hospitality Outlet", { property: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Event Venues"), () => {
      frappe.set_route("List", "Event Venue", { property: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("POS Profiles"), () => {
      frappe.set_route("List", "POS Profile", { vh_property: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Front Desk"), () => {
      frappe.set_route("front-desk");
    }, __("View"));
  },
});
