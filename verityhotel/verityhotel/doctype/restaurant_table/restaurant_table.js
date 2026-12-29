frappe.ui.form.on("Restaurant Table", {
  outlet(frm) {
    if (!frm.doc.outlet) return;
    frappe.db.get_value("Hospitality Outlet", frm.doc.outlet, ["property", "company"], (r) => {
      if (!r) return;
      if (r.company && !frm.doc.company) frm.set_value("company", r.company);
      if (r.property && !frm.doc.property) frm.set_value("property", r.property);
    });
  },

  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("New Restaurant Order"), () => {
      frappe.new_doc("Restaurant Order", {
        company: frm.doc.company,
        property: frm.doc.property,
        outlet: frm.doc.outlet,
        table: frm.doc.name,
        order_type: "Dine-In",
      });
    }).addClass("btn-primary");

    frm.add_custom_button(__("Book Table"), () => {
      frappe.new_doc("Table Reservation", {
        company: frm.doc.company,
        property: frm.doc.property,
        outlet: frm.doc.outlet,
        table: frm.doc.name,
      });
    }, __("Actions"));

    frm.add_custom_button(__("Table Reservations"), () => {
      frappe.set_route("List", "Table Reservation", { table: frm.doc.name });
    }, __("View"));

    frm.add_custom_button(__("Dining Areas"), () => {
      frappe.set_route("List", "Dining Area", { outlet: frm.doc.outlet });
    }, __("View"));
  },
});
