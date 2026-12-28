frappe.ui.form.on("Night Audit", {
  refresh(frm) {
    if (!frm.is_new() && frm.doc.status !== "Completed") {
      frm.add_custom_button(__("Run Night Audit"), () => {
        frm.call("run_audit").then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }
  },
});
