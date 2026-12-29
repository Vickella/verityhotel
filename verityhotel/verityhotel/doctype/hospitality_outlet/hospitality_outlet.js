frappe.ui.form.on("Hospitality Outlet", {
  property(frm) {
    if (!frm.doc.property) return;
    frappe.db.get_value("Hospitality Property", frm.doc.property, ["company", "branch", "default_cost_center", "default_price_list", "default_pos_profile"], (r) => {
      if (!r) return;
      if (r.company && !frm.doc.company) frm.set_value("company", r.company);
      if (r.branch && !frm.doc.branch) frm.set_value("branch", r.branch);
      if (r.default_cost_center && !frm.doc.cost_center) frm.set_value("cost_center", r.default_cost_center);
      if (r.default_price_list && !frm.doc.price_list) frm.set_value("price_list", r.default_price_list);
      if (r.default_pos_profile && !frm.doc.pos_profile) frm.set_value("pos_profile", r.default_pos_profile);
    });
  },

  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("Tables & Dining Areas"), () => {
      frappe.set_route("List", "Restaurant Table", { outlet: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Preparation Stations"), () => {
      frappe.set_route("List", "Preparation Station", { outlet: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Restaurant Orders"), () => {
      frappe.set_route("List", "Restaurant Order", { outlet: frm.doc.name });
    }, __("Manage"));

    frm.add_custom_button(__("Menu Configuration"), () => {
      frappe.set_route("List", "Item", { vh_is_menu_item: 1 });
    }, __("Manage"));

    frm.add_custom_button(__("Open VerityPOS"), () => {
      window.open("/pos", "_blank");
    }, __("View"));
  },
});
