frappe.ui.form.on("Meal Subscription", {
  refresh(frm) {
    if (frm.is_new()) return;
    if (frm.doc.status === "Active") {
      frm.add_custom_button(__("Record Meal"), () => {
        frappe.prompt(
          [{ fieldname: "qty", fieldtype: "Int", label: __("Quantity"), reqd: 1, default: 1 }],
          (v) => frm.call("record_meal", v).then(() => frm.reload_doc()),
          __("Record Canteen Meal")
        );
      }).addClass("btn-primary");
    }
    if ((frm.doc.meals_consumed || 0) > (frm.doc.invoiced_meals || 0)) {
      frm.add_custom_button(__("Generate Consolidated Invoice"), () => {
        frm.call("generate_consolidated_invoice", { submit: 1 }).then((r) => {
          frm.reload_doc();
          if (r.message) frappe.set_route("Form", "Sales Invoice", r.message);
        });
      });
    }
    if (frm.doc.last_invoice) {
      frm.add_custom_button(__("Last Invoice"), () => {
        frappe.set_route("Form", "Sales Invoice", frm.doc.last_invoice);
      }, __("View"));
    }
  },
});
