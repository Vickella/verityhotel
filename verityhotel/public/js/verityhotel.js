frappe.provide("verityhotel");

verityhotel.refresh_workspace_visibility = function () {
  // Dynamically refreshes workspace cards/shortcuts when settings change
  if (frappe.get_route()[0] === "Workspaces" && frappe.get_route()[1] === "VerityHotel") {
    frappe.workspace.reload();
  }
};

// System-wide contextual Link filters for VerityHotel forms
const VH_DOCTYPES = [
  "Hotel Reservation",
  "Guest Folio",
  "Housekeeping Task",
  "Laundry Request",
  "Night Audit",
  "Restaurant Order",
  "Table Reservation",
  "Event Booking",
  "Meal Subscription",
];

VH_DOCTYPES.forEach((dt) => {
  frappe.ui.form.on(dt, {
    setup(frm) {
      if (frm.fields_dict.property) {
        frm.set_query("property", () => {
          const filters = {};
          if (frm.doc.company) filters.company = frm.doc.company;
          return { filters };
        });
      }
      if (frm.fields_dict.outlet) {
        frm.set_query("outlet", () => {
          const filters = {};
          if (frm.doc.company) filters.company = frm.doc.company;
          if (frm.doc.property) filters.property = frm.doc.property;
          return { filters };
        });
      }
      if (frm.fields_dict.room) {
        frm.set_query("room", () => {
          const filters = {};
          if (frm.doc.property) filters.property = frm.doc.property;
          if (frm.doc.room_type) filters.room_type = frm.doc.room_type;
          return { filters };
        });
      }
      if (frm.fields_dict.rate_plan) {
        frm.set_query("rate_plan", () => {
          const filters = {};
          if (frm.doc.company) filters.company = frm.doc.company;
          if (frm.doc.property) filters.property = frm.doc.property;
          return { filters };
        });
      }
      if (frm.fields_dict.table) {
        frm.set_query("table", () => {
          const filters = {};
          if (frm.doc.outlet) filters.outlet = frm.doc.outlet;
          if (frm.doc.property) filters.property = frm.doc.property;
          return { filters };
        });
      }
    },
  });
});
