function _recalculate_reservation_totals(frm) {
  let accomm = 0;
  let svcs = 0;
  const nights = Math.max(
    1,
    frm.doc.arrival_date && frm.doc.departure_date
      ? frappe.datetime.get_day_diff(frm.doc.departure_date, frm.doc.arrival_date)
      : 1
  );
  frm.set_value("num_nights", nights);
  frm.set_value("num_rooms", (frm.doc.rooms || []).length);

  (frm.doc.rooms || []).forEach((row) => {
    row.nights = nights;
    row.amount = flt(flt(row.rate_per_night) * nights, 2);
    accomm += row.amount;
  });
  (frm.doc.services || []).forEach((row) => {
    row.amount = flt(flt(row.qty) * flt(row.rate), 2);
    svcs += row.amount;
  });

  const total = flt(accomm + svcs, 2);
  frm.set_value("accommodation_amount", flt(accomm, 2));
  frm.set_value("additional_charges", flt(svcs, 2));
  frm.set_value("total_amount", total);
  frm.set_value("outstanding_balance", flt(total - flt(frm.doc.deposit_received), 2));
  frm.refresh_field("rooms");
  frm.refresh_field("services");
}

function _recalculate_room_rates(frm) {
  if (!frm.doc.arrival_date || !frm.doc.departure_date) return;
  const rows = frm.doc.rooms || [];
  if (!rows.length) {
    _recalculate_reservation_totals(frm);
    return;
  }
  const promises = rows.map((row) => {
    if (!row.room_type) return Promise.resolve();
    return frappe
      .call({
        method: "verityhotel.accommodation.rates.calculate_nightly_rates",
        args: {
          room_type: row.room_type,
          arrival_date: frm.doc.arrival_date,
          departure_date: frm.doc.departure_date,
          rate_plan: frm.doc.rate_plan || null,
          customer: frm.doc.customer || null,
          adults: row.adults || 1,
          children: row.children || 0,
          property_name: frm.doc.property || null,
        },
      })
      .then((r) => {
        if (r.message) {
          frappe.model.set_value(row.doctype, row.name, "nights", r.message.nights);
          frappe.model.set_value(row.doctype, row.name, "rate_per_night", r.message.average_rate);
          frappe.model.set_value(row.doctype, row.name, "amount", r.message.total_amount);
        }
      });
  });
  Promise.all(promises).then(() => _recalculate_reservation_totals(frm));
}

function _open_receive_payment_dialog(frm) {
  const default_amt = flt(frm.doc.outstanding_balance) > 0 ? flt(frm.doc.outstanding_balance) : flt(frm.doc.deposit_required);
  frappe.prompt(
    [
      { fieldname: "amount", fieldtype: "Currency", label: __("Amount Received ({0})", [frm.doc.currency || "USD"]), reqd: 1, default: default_amt },
      { fieldname: "mode_of_payment", fieldtype: "Link", options: "Mode of Payment", label: __("Mode of Payment") },
      { fieldname: "reference_no", fieldtype: "Data", label: __("Payment Reference / Receipt No") },
      { fieldname: "remarks", fieldtype: "Small Text", label: __("Remarks") },
    ],
    (v) => {
      frm.call("receive_payment", v).then((r) => {
        if (r.message && r.message.payment_entry) {
          const msg = r.message.allocated_to_invoice
            ? __("Payment {0} allocated to Invoice {1}", [r.message.payment_entry, r.message.allocated_to_invoice])
            : __("Advance Payment {0} recorded", [r.message.payment_entry]);
          frappe.show_alert({ message: msg, indicator: "green" });
        }
        frm.reload_doc();
      });
    },
    __("Receive Payment — {0}", [frm.doc.customer || frm.doc.name]),
    __("Receive Payment")
  );
}

frappe.ui.form.on("Hotel Reservation", {
  setup(frm) {
    frm.set_query("room", "rooms", (doc, cdt, cdn) => {
      const row = locals[cdt][cdn];
      const filters = { operational_status: ["!=", "Out of Service"] };
      if (doc.property) filters.property = doc.property;
      if (row.room_type) filters.room_type = row.room_type;
      return { filters };
    });
    frm.set_query("rate_plan", (doc) => {
      const filters = { is_active: 1 };
      if (doc.company) filters.company = doc.company;
      return { filters };
    });
  },

  property(frm) {
    if (!frm.doc.property) return;
    frappe.db.get_value("Hospitality Property", frm.doc.property, ["branch", "currency"], (r) => {
      if (r) {
        if (r.branch && !frm.doc.branch) frm.set_value("branch", r.branch);
        if (r.currency) frm.set_value("currency", r.currency);
      }
      _recalculate_room_rates(frm);
    });
  },

  rate_plan(frm) {
    if (["Confirmed Reservation", "Checked In", "Checked Out", "Closed"].includes(frm.doc.status)) return;
    if (frm.doc.rate_plan) {
      frappe.db.get_value("Rate Plan", frm.doc.rate_plan, ["currency", "meal_plan"], (r) => {
        if (r) {
          if (r.currency) frm.set_value("currency", r.currency);
          if (r.meal_plan) frm.set_value("meal_plan", r.meal_plan);
        }
        _recalculate_room_rates(frm);
      });
    } else {
      _recalculate_room_rates(frm);
    }
  },

  arrival_date(frm) {
    if (!["Confirmed Reservation", "Checked In", "Checked Out", "Closed"].includes(frm.doc.status)) {
      _recalculate_room_rates(frm);
    }
  },

  departure_date(frm) {
    if (!["Confirmed Reservation", "Checked In", "Checked Out", "Closed"].includes(frm.doc.status)) {
      _recalculate_room_rates(frm);
    }
  },

  customer(frm) {
    if (!["Confirmed Reservation", "Checked In", "Checked Out", "Closed"].includes(frm.doc.status)) {
      _recalculate_room_rates(frm);
    }
  },

  refresh(frm) {
    if (frm.is_new()) return;
    const st = frm.doc.status;

    // 1. Inquiry / Quotation / Provisional / Waitlisted
    if (["Inquiry", "Quotation", "Provisional Reservation", "Waitlisted"].includes(st)) {
      frm.add_custom_button(__("Confirm Reservation"), () => {
        frm.call("confirm_reservation").then(() => frm.reload_doc());
      }).addClass("btn-primary");

      if (!frm.doc.quotation) {
        frm.add_custom_button(__("Create Quotation"), () => {
          frm.call("create_quotation").then((r) => {
            if (r.message) frappe.set_route("Form", "Quotation", r.message);
          });
        }, __("Actions"));
      }
    }

    // 2. Confirmed / Provisional -> Check In
    if (["Confirmed Reservation", "Provisional Reservation"].includes(st)) {
      frm.add_custom_button(__("Check In"), () => {
        frm.call("check_in_reservation").then(() => frm.reload_doc());
      }).addClass("btn-primary");

      frm.add_custom_button(__("Mark No-Show"), () => {
        frm.call("mark_no_show").then(() => frm.reload_doc());
      }, __("Actions"));
    }

    // 3. Checked In -> Check Out, Add Charge, Extend Stay, Transfer Room
    if (st === "Checked In") {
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

      if (frm.doc.guest_folio) {
        frm.add_custom_button(__("Add Charge"), () => {
          frappe.prompt(
            [
              { fieldname: "description", fieldtype: "Data", label: __("Description"), reqd: 1 },
              { fieldname: "category", fieldtype: "Select", label: __("Category"), options: "Accommodation\nRestaurant\nBar\nRoom Service\nLaundry\nConference\nOther", default: "Other" },
              { fieldname: "amount", fieldtype: "Currency", label: __("Amount"), reqd: 1 },
            ],
            (v) => {
              frappe.call({
                method: "add_charge",
                doc: { doctype: "Guest Folio", name: frm.doc.guest_folio },
                args: v,
                callback: () => frm.reload_doc(),
              });
            },
            __("Add Charge to Folio")
          );
        }, __("Actions"));

        frm.add_custom_button(__("Generate Invoice"), () => {
          frappe.call({
            method: "generate_sales_invoice",
            doc: { doctype: "Guest Folio", name: frm.doc.guest_folio },
            args: { submit: 1, allocate_advances: 1 },
            callback: (r) => {
              if (r.message) {
                frappe.show_alert({ message: __("Invoice {0} generated", [r.message]), indicator: "green" });
                frappe.set_route("Form", "Sales Invoice", r.message);
              }
            },
          });
        }, __("Billing"));
      }

      if ((frm.doc.rooms || []).length) {
        frm.add_custom_button(__("Transfer Room"), () => {
          const room_opts = (frm.doc.rooms || []).map((r) => ({
            label: `${r.room || r.room_type} (${r.name})`,
            value: r.name,
          }));
          frappe.prompt(
            [
              { fieldname: "reservation_room_name", fieldtype: "Select", label: __("Current Room"), options: room_opts, reqd: 1, default: room_opts[0].value },
              { fieldname: "new_room", fieldtype: "Link", options: "Hotel Room", label: __("New Room"), reqd: 1, get_query: () => ({ filters: { property: frm.doc.property, operational_status: "Available" } }) },
              { fieldname: "reason", fieldtype: "Small Text", label: __("Reason") },
            ],
            (v) => frm.call("transfer_room", v).then(() => frm.reload_doc()),
            __("Transfer Room")
          );
        }, __("Actions"));
      }
    }

    // Quick New Guest on Draft/Provisional
    if (["Inquiry", "Quotation", "Provisional Reservation", "Confirmed Reservation"].includes(st)) {
      frm.add_custom_button(__("New Guest"), () => {
        frappe.prompt(
          [
            { fieldname: "full_name", fieldtype: "Data", label: __("Guest Full Name"), reqd: 1 },
            { fieldname: "phone", fieldtype: "Data", label: __("Phone") },
            { fieldname: "email", fieldtype: "Data", label: __("Email") },
            { fieldname: "id_type", fieldtype: "Select", label: __("ID Type"), options: "\nNational ID\nPassport\nDriver License" },
            { fieldname: "id_number", fieldtype: "Data", label: __("ID / Passport Number") },
          ],
          (v) => {
            frappe.call({
              method: "verityhotel.verityhotel.doctype.guest_profile.guest_profile.create_quick_guest",
              args: Object.assign({}, v, { customer: frm.doc.customer || null }),
              callback: (r) => {
                if (r.message) {
                  frm.set_value("guest", r.message.name);
                  frappe.show_alert({ message: __("Guest {0} created and linked", [r.message.full_name]), indicator: "green" });
                }
              },
            });
          },
          __("Quick Create Guest Profile")
        );
      }, __("Actions"));
    }

    // 4. Receive Payment (shown whenever not Cancelled/No-Show and balance/deposit applicable)
    if (!["Cancelled", "No-Show"].includes(st) && flt(frm.doc.outstanding_balance) > 0) {
      frm.add_custom_button(__("Receive Payment"), () => _open_receive_payment_dialog(frm), __("Billing"));
    }

    // 5. Cancel Reservation (pre-check-in only)
    if (["Inquiry", "Quotation", "Provisional Reservation", "Confirmed Reservation", "Waitlisted"].includes(st)) {
      frm.add_custom_button(__("Cancel Reservation"), () => {
        frappe.prompt(
          [{ fieldname: "reason", fieldtype: "Small Text", label: __("Cancellation Reason"), reqd: 1 }],
          (v) => frm.call("cancel_reservation", v).then(() => frm.reload_doc()),
          __("Cancel Reservation")
        );
      }, __("Actions"));
    }

    // 6. Navigation Links
    if (frm.doc.guest_folio) {
      frm.add_custom_button(__("Open Guest Folio"), () => {
        frappe.set_route("Form", "Guest Folio", frm.doc.guest_folio);
      }, __("View"));
    }
    if (frm.doc.quotation) {
      frm.add_custom_button(__("Open Quotation"), () => {
        frappe.set_route("Form", "Quotation", frm.doc.quotation);
      }, __("View"));
    }
  },
});

frappe.ui.form.on("Reservation Room", {
  room(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    if (row.room) {
      frappe.db.get_value("Hotel Room", row.room, ["room_type"], (r) => {
        if (r && r.room_type && row.room_type !== r.room_type) {
          frappe.model.set_value(cdt, cdn, "room_type", r.room_type);
        } else {
          _recalculate_room_rates(frm);
        }
      });
    }
  },
  room_type(frm) {
    _recalculate_room_rates(frm);
  },
  adults(frm) {
    _recalculate_room_rates(frm);
  },
  children(frm) {
    _recalculate_room_rates(frm);
  },
  rate_per_night(frm) {
    _recalculate_reservation_totals(frm);
  },
  rooms_remove(frm) {
    _recalculate_reservation_totals(frm);
  },
});
