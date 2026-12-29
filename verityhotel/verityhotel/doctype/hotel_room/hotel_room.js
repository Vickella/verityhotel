frappe.ui.form.on("Hotel Room", {
  room_type(frm) {
    if (!frm.doc.room_type || frm.doc.override_room_type_defaults) return;
    frappe.db.get_value(
      "Room Type",
      frm.doc.room_type,
      ["max_adults", "max_children", "default_bed_configuration", "default_item", "amenities"],
      (r) => {
        if (!r) return;
        frm.set_value("max_adults", r.max_adults);
        frm.set_value("max_children", r.max_children);
        frm.set_value("bed_configuration", r.default_bed_configuration);
        frm.set_value("default_billing_item", r.default_item);
        frm.set_value("amenities", r.amenities);
      }
    );
  },

  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("New Reservation"), () => {
      frappe.new_doc("Hotel Reservation", {
        company: frm.doc.company,
        property: frm.doc.property,
      });
    }, __("Actions"));

    frm.add_custom_button(__("Housekeeping Tasks"), () => {
      frappe.set_route("List", "Housekeeping Task", { room: frm.doc.name });
    }, __("View"));

    if (frm.doc.room_type) {
      frm.add_custom_button(__("Room Type & Rates"), () => {
        frappe.set_route("Form", "Room Type", frm.doc.room_type);
      }, __("View"));
    }
  },
});
