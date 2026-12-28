frappe.ui.form.on("Housekeeping Task", {
  refresh(frm) {
    if (!frm.is_new() && !["Completed", "Cancelled"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Complete Cleaning"), () => {
        frm.call("complete_cleaning", { require_inspection: 0 }).then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }
  },
});
