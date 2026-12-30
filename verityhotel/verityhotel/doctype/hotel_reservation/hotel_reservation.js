function _recalculate_reservation_totals(frm) {
  let accomm = 0;
  let svcs = 0;
  let adults = 0;
  let children = 0;
  let active_rooms = 0;

  const nights = Math.max(
    1,
    frm.doc.arrival_date && frm.doc.departure_date
      ? frappe.datetime.get_day_diff(frm.doc.departure_date, frm.doc.arrival_date)
      : 1
  );
  frm.set_value("num_nights", nights);

  (frm.doc.rooms || []).forEach((row) => {
    row.nights = nights;
    if (row.status === "Cancelled") {
      row.amount = 0;
      return;
    }
    active_rooms += 1;
    adults += cint(row.adults || 0);
    children += cint(row.children || 0);
    row.amount = flt(flt(row.rate_per_night) * nights, 2);
    accomm += row.amount;
  });

  (frm.doc.services || []).forEach((row) => {
    row.amount = flt(flt(row.qty) * flt(row.rate), 2);
    svcs += row.amount;
  });

  const total = flt(accomm + svcs, 2);
  frm.set_value("num_rooms", active_rooms);
  frm.set_value("num_adults", active_rooms ? adults : cint(frm.doc.num_adults || 1));
  frm.set_value("num_children", children);
  frm.set_value("total_guests", cint(frm.doc.num_adults || 0) + children);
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
    if (!row.room_type || row.status === "Cancelled") return Promise.resolve();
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

function _parse_occupants(row) {
  if (!row.occupants_json) return [];
  try {
    const parsed = JSON.parse(row.occupants_json);
    return Array.isArray(parsed) ? parsed : [];
  } catch (e) {
    return [];
  }
}

function _open_occupants_dialog(frm, cdt, cdn) {
  const row = locals[cdt][cdn];
  const existing = _parse_occupants(row);
  const d = new frappe.ui.Dialog({
    title: __("Room Occupants — {0}", [row.room || row.room_type || `Row #${row.idx}`]),
    size: "large",
    fields: [
      {
        fieldname: "occupants",
        fieldtype: "Table",
        label: __("Occupants"),
        cannot_add_rows: false,
        in_place_edit: true,
        data: existing,
        fields: [
          {
            fieldname: "guest",
            fieldtype: "Link",
            options: "Guest Profile",
            label: __("Guest Profile"),
            in_list_view: 1,
            onchange: function () {
              const g_id = this.get_value();
              const grid_row = this.grid_row;
              if (!g_id || !grid_row) return;
              frappe.db.get_value("Guest Profile", g_id, ["full_name", "phone", "id_number"], (r) => {
                if (r) {
                  grid_row.on_grid_fields_dict.guest_name.set_value(r.full_name || "");
                  grid_row.on_grid_fields_dict.phone.set_value(r.phone || "");
                  grid_row.on_grid_fields_dict.id_number.set_value(r.id_number || "");
                }
              });
            },
          },
          { fieldname: "guest_name", fieldtype: "Data", label: __("Guest Name"), in_list_view: 1, reqd: 1 },
          { fieldname: "guest_type", fieldtype: "Select", label: __("Type"), options: "Adult\nChild", default: "Adult", in_list_view: 1 },
          { fieldname: "phone", fieldtype: "Data", label: __("Phone"), in_list_view: 1 },
          { fieldname: "id_number", fieldtype: "Data", label: __("ID / Passport"), in_list_view: 1 },
          { fieldname: "is_primary", fieldtype: "Check", label: __("Primary"), in_list_view: 1 },
        ],
      },
    ],
    primary_action_label: __("Save Occupants"),
    primary_action(values) {
      const occs = (values.occupants || []).filter((o) => o.guest_name || o.guest);
      const adults = occs.filter((o) => (o.guest_type || "Adult") === "Adult").length;
      const children = occs.filter((o) => o.guest_type === "Child").length;
      const names = occs
        .map((o) => (o.is_primary ? `${o.guest_name} (Primary)` : o.guest_name))
        .filter(Boolean)
        .join(", ");

      frappe.model.set_value(cdt, cdn, "occupants_json", JSON.stringify(occs));
      frappe.model.set_value(cdt, cdn, "guest_names", names || "Unassigned");
      if (occs.length) {
        frappe.model.set_value(cdt, cdn, "adults", adults);
        frappe.model.set_value(cdt, cdn, "children", children);
      }
      const primary = occs.find((o) => o.is_primary && o.guest);
      if (primary && !frm.doc.guest) {
        frm.set_value("guest", primary.guest);
      }
      d.hide();
      _recalculate_room_rates(frm);
    },
  });
  d.show();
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

function _prompt_group_room_selection(frm, target_status, title, btn_label, callback) {
  const eligible = (frm.doc.rooms || []).filter((r) => r.status === target_status);
  if (eligible.length <= 1) {
    callback(eligible.map((r) => r.name));
    return;
  }
  const fields = eligible.map((r) => ({
    fieldname: `rm_${r.name}`,
    fieldtype: "Check",
    label: `${r.room || r.room_type} — ${r.guest_names || "Unassigned"}`,
    default: 1,
  }));
  frappe.prompt(
    fields,
    (vals) => {
      const selected = eligible.filter((r) => vals[`rm_${r.name}`]).map((r) => r.name);
      if (!selected.length) {
        frappe.msgprint(__("Please select at least one room."));
        return;
      }
      callback(selected);
    },
    title,
    btn_label
  );
}

function _open_allocate_rooms_dialog(frm) {
  if (!frm.doc.property || !frm.doc.arrival_date || !frm.doc.departure_date) {
    frappe.msgprint(__("Please select Property, Arrival Date, and Departure Date first."));
    return;
  }
  const existing = frm.doc.rooms || [];
  const default_rt = frm.doc.preferred_room_type || (existing[0] && existing[0].room_type) || "";
  const is_blank_single = existing.length <= 1 && (!existing[0] || (!existing[0].room_type && !existing[0].room));

  frappe.prompt(
    [
      { fieldname: "room_type", fieldtype: "Link", options: "Room Type", label: __("Room Type"), reqd: 1, default: default_rt, get_query: () => ({ filters: { company: frm.doc.company } }) },
      { fieldname: "rooms_count", fieldtype: "Int", label: __("Number of Rooms"), reqd: 1, default: frm.doc.requested_rooms || 1 },
      { fieldname: "adults", fieldtype: "Int", label: __("Total Adults to Accommodate"), reqd: 1, default: frm.doc.requested_adults || 1 },
      { fieldname: "children", fieldtype: "Int", label: __("Total Children to Accommodate"), default: frm.doc.requested_children || 0 },
      { fieldname: "assign_physical_rooms", fieldtype: "Check", label: __("Auto-assign Available Physical Rooms"), default: 1 },
      { fieldname: "replace_existing", fieldtype: "Check", label: __("Replace Existing Allocation Rows"), default: is_blank_single ? 1 : 0 },
    ],
    (v) => {
      const count = Math.max(1, cint(v.rooms_count));
      frappe.call({
        method: "verityhotel.accommodation.availability.get_available_rooms",
        args: {
          property_name: frm.doc.property,
          arrival_date: frm.doc.arrival_date,
          departure_date: frm.doc.departure_date,
          room_type: v.room_type,
          exclude_reservation: frm.is_new() ? null : frm.doc.name,
        },
        callback(r) {
          const data = r.message || {};
          const pool = (data.available_rooms || []).map((rm) => rm.name);
          const used = new Set(v.replace_existing ? [] : (frm.doc.rooms || []).map((x) => x.room).filter(Boolean));
          const free_pool = pool.filter((name) => !used.has(name));

          if (v.assign_physical_rooms && free_pool.length < count) {
            frappe.msgprint(__("Only {0} physical room(s) of type {1} are available; remaining rows will be left unallocated.", [free_pool.length, v.room_type]));
          }

          if (v.replace_existing) {
            frm.clear_table("rooms");
          }

          const base_adults = Math.floor(cint(v.adults) / count);
          let rem_adults = cint(v.adults) % count;
          const base_children = Math.floor(cint(v.children) / count);
          let rem_children = cint(v.children) % count;

          for (let i = 0; i < count; i++) {
            const row = frm.add_child("rooms");
            row.room_type = v.room_type;
            row.adults = Math.max(1, base_adults + (rem_adults-- > 0 ? 1 : 0));
            row.children = Math.max(0, base_children + (rem_children-- > 0 ? 1 : 0));
            if (v.assign_physical_rooms && free_pool.length) {
              row.room = free_pool.shift();
            }
          }
          frm.refresh_field("rooms");
          _recalculate_room_rates(frm);
          frappe.show_alert({ message: __("Generated {0} room allocation row(s).", [count]), indicator: "green" });
        },
      });
    },
    __("Allocate Rooms"),
    __("Generate & Allocate")
  );
}

frappe.ui.form.on("Hotel Reservation", {
  setup(frm) {
    frm.set_query("room", "rooms", (doc, cdt, cdn) => {
      const row = locals[cdt][cdn];
      const used = (doc.rooms || [])
        .filter((r) => r.name !== row.name && r.room)
        .map((r) => r.room);
      const filters = { operational_status: ["!=", "Out of Service"] };
      if (doc.property) filters.property = doc.property;
      if (row.room_type) filters.room_type = row.room_type;
      if (used.length) filters.name = ["not in", used];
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
    if (frm.is_new() || ["Inquiry", "Quotation", "Provisional Reservation", "Confirmed Reservation", "Waitlisted"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Allocate Rooms"), () => _open_allocate_rooms_dialog(frm), __("Room & Guests"));
    }

    if (frm.is_new()) return;
    const st = frm.doc.status;
    const rooms = frm.doc.rooms || [];
    const unassigned = rooms.filter((r) => !r.room && r.status !== "Cancelled");
    const reserved_rooms = rooms.filter((r) => r.status === "Reserved");
    const checked_in_rooms = rooms.filter((r) => r.status === "Checked In");

    // 1. Pre-check-in contextual actions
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

    // Add Room & Add Occupants (pre-checkout)
    if (!["Checked Out", "Closed", "Cancelled", "No-Show"].includes(st)) {
      frm.add_custom_button(__("Add Room"), () => {
        frm.add_child("rooms", { adults: 1, children: 0, status: "Reserved" });
        frm.refresh_field("rooms");
      }, __("Room & Guests"));

      if (rooms.length) {
        frm.add_custom_button(__("Add Occupants"), () => {
          const target = rooms[0];
          _open_occupants_dialog(frm, target.doctype, target.name);
        }, __("Room & Guests"));
      }

      if (unassigned.length) {
        const alloc_label = unassigned.length > 1 ? __("Bulk Allocate Rooms") : __("Allocate Available Room");
        frm.add_custom_button(alloc_label, () => {
          frm.call("allocate_available_rooms").then((r) => {
            if (r.message) {
              frappe.show_alert({ message: __("Allocated {0} room(s)", [r.message.allocated]), indicator: "green" });
            }
            frm.reload_doc();
          });
        }, __("Room & Guests"));
      }
    }

    // 2. Check In (supports full or partial group check-in)
    if (["Confirmed Reservation", "Provisional Reservation", "Checked In"].includes(st) && reserved_rooms.length) {
      frm.add_custom_button(__("Check In"), () => {
        _prompt_group_room_selection(frm, "Reserved", __("Select Rooms to Check In"), __("Check In"), (selected) => {
          frm.call("check_in_reservation", { room_rows: selected }).then(() => frm.reload_doc());
        });
      }).addClass("btn-primary");
    }

    if (["Confirmed Reservation", "Provisional Reservation"].includes(st)) {
      frm.add_custom_button(__("Mark No-Show"), () => {
        frm.call("mark_no_show").then(() => frm.reload_doc());
      }, __("Actions"));
    }

    // 3. Checked In -> Check Out, Add Charge, Extend Stay, Transfer Room, Generate Invoice
    if (st === "Checked In" && checked_in_rooms.length) {
      frm.add_custom_button(__("Check Out"), () => {
        _prompt_group_room_selection(frm, "Checked In", __("Select Rooms to Check Out"), __("Check Out"), (selected) => {
          frm.call("check_out_reservation", { generate_invoice: 1, room_rows: selected }).then(() => frm.reload_doc());
        });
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

      if (rooms.length) {
        frm.add_custom_button(__("Transfer Room"), () => {
          const room_opts = rooms.map((r) => ({
            label: `${r.room || r.room_type} (${r.guest_names || r.name})`,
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
      }, __("Room & Guests"));
    }

    // 4. Receive Payment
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
  manage_occupants(frm, cdt, cdn) {
    _open_occupants_dialog(frm, cdt, cdn);
  },
  guest_names(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    const existing = _parse_occupants(row);
    const by_name = {};
    existing.forEach((o) => {
      if (o.guest_name) by_name[o.guest_name.trim().toLowerCase()] = o;
    });
    const raw = (row.guest_names || "").trim();
    if (!raw || raw === "Unassigned") {
      frappe.model.set_value(cdt, cdn, "occupants_json", JSON.stringify([]));
      return;
    }
    const parsed = raw
      .split(",")
      .map((s) => s.replace(/\s*\(Primary\)\s*$/i, "").trim())
      .filter(Boolean)
      .map((nm, idx) => {
        const match = by_name[nm.toLowerCase()];
        return match
          ? Object.assign({}, match, { guest_name: nm })
          : { guest_name: nm, guest_type: "Adult", is_primary: idx === 0 && row.idx === 1 ? 1 : 0 };
      });
    frappe.model.set_value(cdt, cdn, "occupants_json", JSON.stringify(parsed));
  },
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
