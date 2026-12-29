frappe.ui.form.on("Room Type", {
  company(frm) {
    if (frm.doc.company && !frm.doc.currency) {
      frappe.db.get_value("Company", frm.doc.company, "default_currency", (r) => {
        if (r && r.default_currency) frm.set_value("currency", r.default_currency);
      });
    }
  },

  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("View Rooms"), () => {
      frappe.set_route("List", "Hotel Room", { room_type: frm.doc.name });
    }, __("View"));

    frm.add_custom_button(__("Shared Rate Plans"), () => {
      frappe.set_route("List", "Rate Plan");
    }, __("View"));

    frm.add_custom_button(__("Preview Nightly Rate"), () => {
      frappe.prompt(
        [
          { fieldname: "arrival_date", fieldtype: "Date", label: __("Arrival Date"), reqd: 1, default: frappe.datetime.get_today() },
          { fieldname: "departure_date", fieldtype: "Date", label: __("Departure Date"), reqd: 1, default: frappe.datetime.add_days(frappe.datetime.get_today(), 1) },
          { fieldname: "adults", fieldtype: "Int", label: __("Adults"), default: frm.doc.max_adults || 1 },
          { fieldname: "children", fieldtype: "Int", label: __("Children"), default: 0 },
          { fieldname: "customer", fieldtype: "Link", options: "Customer", label: __("Customer (Optional)") },
          { fieldname: "rate_plan", fieldtype: "Link", options: "Rate Plan", label: __("Shared Rate Plan (Optional)") },
        ],
        (v) => {
          frappe.call({
            method: "verityhotel.accommodation.rates.calculate_nightly_rates",
            args: {
              room_type: frm.doc.name,
              arrival_date: v.arrival_date,
              departure_date: v.departure_date,
              adults: v.adults,
              children: v.children,
              customer: v.customer || null,
              rate_plan: v.rate_plan || null,
              property_name: frm.doc.property || null,
            },
            callback(r) {
              if (!r.message) return;
              const m = r.message;
              frappe.msgprint({
                title: __("Rate Preview: {0}", [frm.doc.room_type_name]),
                message: __(
                  "<p><b>Nights:</b> {0}</p><p><b>Average Nightly Rate:</b> {1}</p><p><b>Total Room Amount:</b> {2}</p>",
                  [m.nights, format_currency(m.average_rate, frm.doc.currency), format_currency(m.total_amount, frm.doc.currency)]
                ),
                indicator: "blue",
              });
            },
          });
        },
        __("Preview Nightly Rate")
      );
    }, __("Actions"));
  },
});
