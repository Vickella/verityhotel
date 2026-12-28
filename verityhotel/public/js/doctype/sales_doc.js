for (const dt of ["Quotation", "Sales Order", "Sales Invoice"]) {
  frappe.ui.form.on(dt, {
    refresh(frm) {
      if (frm.doc.vh_transaction_type) {
        frm.set_df_property("verityhotel_section", "hidden", 0);
      }
    },
  });
}
