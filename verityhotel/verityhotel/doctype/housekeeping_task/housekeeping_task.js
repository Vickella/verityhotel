frappe.ui.form.on("Housekeeping Task", {
  refresh(frm) {
    if (frm.is_new()) return;
    if (!["Completed", "Cancelled"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Complete Cleaning"), () => {
        frm.call("complete_cleaning", { require_inspection: 0 }).then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }
    if (frm.doc.room) {
      frm.add_custom_button(__("Open Room"), () => {
        frappe.set_route("Form", "Hotel Room", frm.doc.room);
      }, __("View"));
    }
    frm.add_custom_button(__("Report Maintenance Issue"), () => {
      frappe.prompt(
        [
          { fieldname: "issue_description", fieldtype: "Small Text", label: __("Issue Description"), reqd: 1 },
          { fieldname: "block_room", fieldtype: "Check", label: __("Block Room for Maintenance"), default: 1 },
        ],
        (v) => frm.call("report_maintenance_issue", v).then(() => frm.reload_doc()),
        __("Report Room Maintenance Issue")
      );
    }, __("Actions"));

    frm.add_custom_button(__("Lost and Found"), () => {
      frappe.set_route("List", "Lost and Found", frm.doc.room ? { room: frm.doc.room } : {});
    }, __("Guest Services"));

    frm.add_custom_button(__("Laundry Requests"), () => {
      frappe.set_route("List", "Laundry Request", frm.doc.room ? { room: frm.doc.room } : {});
    }, __("Guest Services"));
  },
});
