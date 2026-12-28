frappe.ui.form.on("Hotel Reservation", {
  refresh(frm) {
    if (frm.is_new()) return;

    if (["Inquiry", "Quotation", "Provisional Reservation", "Waitlisted"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Confirm Reservation"), () => {
        frm.call("confirm_reservation").then(() => frm.reload_doc());
      }, __("Actions"));
    }

    if (["Confirmed Reservation", "Provisional Reservation"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Check In"), () => {
        frm.call("check_in_reservation").then(() => frm.reload_doc());
      }).addClass("btn-primary");
    }

    if (frm.doc.status === "Checked In") {
      frm.add_custom_button(__("Check Out"), () => {
        frm.call("check_out_reservation", { generate_invoice: 1 }).then(() => frm.reload_doc());
      }).addClass("btn-primary");

      frm.add_custom_button(__("Extend Stay"), () => {
        frappe.prompt(
          [{ fieldname: "new_departure_date", fieldtype: "Date", label: __("New Departure Date"), reqd: 1, default: frm.doc.departure_date }],
          (v) => frm.call("extend_stay", v).then(() => frm.reload_doc()),
          __("Extend Stay")
        );
      }, __("Actions"));
    }

    if (!["Checked Out", "Closed", "Cancelled", "No-Show"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Record Deposit"), () => {
        frappe.prompt(
          [
            { fieldname: "amount", fieldtype: "Currency", label: __("Deposit Amount"), reqd: 1, default: frm.doc.deposit_required || frm.doc.outstanding_balance },
            { fieldname: "mode_of_payment", fieldtype: "Link", options: "Mode of Payment", label: __("Mode of Payment") },
          ],
          (v) => frm.call("create_deposit_payment_entry", v).then(() => frm.reload_doc()),
          __("Record Advance Deposit")
        );
      }, __("Actions"));

      if (!frm.doc.quotation) {
        frm.add_custom_button(__("Create Quotation"), () => {
          frm.call("create_quotation").then((r) => {
            if (r.message) frappe.set_route("Form", "Quotation", r.message);
          });
        }, __("Actions"));
      }
    }

    if (frm.doc.guest_folio) {
      frm.add_custom_button(__("Open Guest Folio"), () => {
        frappe.set_route("Form", "Guest Folio", frm.doc.guest_folio);
      });
    }
  },
});
