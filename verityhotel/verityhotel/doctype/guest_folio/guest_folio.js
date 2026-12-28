frappe.ui.form.on("Guest Folio", {
  refresh(frm) {
    if (frm.is_new()) return;

    if (frm.doc.status !== "Closed") {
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
      }, __("Actions"));

      if (flt(frm.doc.balance) > 0) {
        frm.add_custom_button(__("Receive Payment"), () => {
          frappe.prompt(
            [
              { fieldname: "amount", fieldtype: "Currency", label: __("Amount Received"), reqd: 1, default: frm.doc.balance },
              { fieldname: "mode_of_payment", fieldtype: "Link", options: "Mode of Payment", label: __("Mode of Payment") },
              { fieldname: "reference_no", fieldtype: "Data", label: __("Reference No") },
              { fieldname: "remarks", fieldtype: "Small Text", label: __("Remarks") },
            ],
            (v) => frm.call("receive_payment", v).then(() => frm.reload_doc()),
            __("Receive Folio Payment")
          );
        }, __("Billing"));
      }

      frm.add_custom_button(__("Generate Sales Invoice"), () => {
        frm.call("generate_sales_invoice", { submit: 1, allocate_advances: 1 }).then((r) => {
          if (r.message) {
            frappe.show_alert({ message: __("Invoice {0} created", [r.message]), indicator: "green" });
            frm.reload_doc();
          }
        });
      }).addClass("btn-primary");
    }

    if (frm.doc.reservation) {
      frm.add_custom_button(__("Open Reservation"), () => {
        frappe.set_route("Form", "Hotel Reservation", frm.doc.reservation);
      }, __("View"));
    }
  },
});
