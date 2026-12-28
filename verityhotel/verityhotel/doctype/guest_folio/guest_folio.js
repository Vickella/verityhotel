frappe.ui.form.on("Guest Folio", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status === "Closed") return;

    frm.add_custom_button(__("Add Charge"), () => {
      frappe.prompt(
        [
          { fieldname: "description", fieldtype: "Data", label: __("Description"), reqd: 1 },
          { fieldname: "category", fieldtype: "Select", label: __("Category"), options: "Accommodation\nRestaurant\nBar\nRoom Service\nLaundry\nConference\nOther", default: "Other" },
          { fieldname: "amount", fieldtype: "Currency", label: __("Amount"), reqd: 1 },
        ],
        (v) => frm.call("add_charge", v).then(() => frm.reload_doc()),
        __("Add Folio Charge")
      );
    });

    frm.add_custom_button(__("Generate Sales Invoice"), () => {
      frm.call("generate_sales_invoice", { submit: 1, allocate_advances: 1 }).then((r) => {
        if (r.message) {
          frappe.show_alert({ message: __("Invoice {0} created", [r.message]), indicator: "green" });
          frm.reload_doc();
        }
      });
    }).addClass("btn-primary");
  },
});
