frappe.ui.form.on("Event Booking", {
  venue(frm) {
    if (!frm.doc.venue) return;
    frappe.db.get_value("Event Venue", frm.doc.venue, ["property", "company", "capacity"], (r) => {
      if (r) {
        if (r.company && !frm.doc.company) frm.set_value("company", r.company);
        if (r.property && !frm.doc.property) frm.set_value("property", r.property);
        if (r.capacity && !frm.doc.expected_attendees) frm.set_value("expected_attendees", r.capacity);
      }
    });
  },
  refresh(frm) {
    if (frm.is_new()) return;
    if (["Inquiry", "Quotation"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Confirm Event"), () => {
        frm.call("confirm_event").then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }
    if (!frm.doc.quotation && frm.doc.status !== "Cancelled") {
      frm.add_custom_button(__("Create Quotation"), () => {
        frm.call("create_quotation").then((r) => {
          if (r.message) frappe.set_route("Form", "Quotation", r.message);
        });
      }, __("Actions"));
    }
    if (frm.doc.status !== "Cancelled") {
      frm.add_custom_button(__("Record Deposit"), () => {
        frappe.prompt(
          [
            { fieldname: "amount", fieldtype: "Currency", label: __("Deposit Amount"), reqd: 1, default: frm.doc.deposit_required || frm.doc.outstanding_balance },
            { fieldname: "mode_of_payment", fieldtype: "Link", options: "Mode of Payment", label: __("Mode of Payment") },
          ],
          (v) => frm.call("create_deposit_payment_entry", v).then(() => frm.reload_doc()),
          __("Record Event Deposit")
        );
      }, __("Actions"));
    }
    if (!frm.doc.sales_invoice && ["Confirmed", "In Progress", "Completed"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Generate Final Invoice"), () => {
        frm.call("generate_final_invoice", { submit: 1, allocate_advances: 1 }).then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }
    if (["Confirmed", "In Progress"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Complete Event"), () => {
        frm.call("complete_event").then(() => frm.reload_doc());
      }, __("Actions"));
    }
    if (!["Completed", "Cancelled"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Cancel Event"), () => {
        frappe.prompt(
          [{ fieldname: "reason", fieldtype: "Small Text", label: __("Cancellation Reason") }],
          (v) => frm.call("cancel_event", v).then(() => frm.reload_doc()),
          __("Cancel Event")
        );
      }, __("Actions"));
    }
    if (frm.doc.sales_invoice) {
      frm.add_custom_button(__("Sales Invoice"), () => {
        frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice);
      }, __("View"));
    }
    if (frm.doc.quotation) {
      frm.add_custom_button(__("Quotation"), () => {
        frappe.set_route("Form", "Quotation", frm.doc.quotation);
      }, __("View"));
    }
  },
});
