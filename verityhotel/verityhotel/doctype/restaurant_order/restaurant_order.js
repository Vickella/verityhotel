frappe.ui.form.on("Restaurant Order", {
  table(frm) {
    if (!frm.doc.table) return;
    frappe.db.get_value("Restaurant Table", frm.doc.table, ["outlet", "property", "company"], (r) => {
      if (r) {
        if (r.company && !frm.doc.company) frm.set_value("company", r.company);
        if (r.property && !frm.doc.property) frm.set_value("property", r.property);
        if (r.outlet) frm.set_value("outlet", r.outlet);
      }
    });
  },
  refresh(frm) {
    if (frm.is_new()) return;

    if (!["Paid", "Charged to Room", "Cancelled"].includes(frm.doc.status)) {
      frm.add_custom_button(__("Send to Kitchen"), () => {
        frm.call("send_to_kitchen").then((r) => {
          frappe.show_alert({ message: __("Sent to Kitchen"), indicator: "green" });
          frm.reload_doc();
        });
      }).addClass("btn-primary");

      frm.add_custom_button(__("Open in VerityPOS"), () => {
        window.open(`/pos?restaurant_order=${encodeURIComponent(frm.doc.name)}`, "_blank");
      }, __("Billing"));

      frm.add_custom_button(__("Settle via VerityPOS"), () => {
        frappe.call({
          method: "verityhotel.integrations.veritypos.settle_order_via_pos",
          args: { order_name: frm.doc.name },
          callback(r) {
            if (r.message) {
              frappe.show_alert({ message: __("Settled in Invoice {0}", [r.message]), indicator: "green" });
              frm.reload_doc();
            }
          },
        });
      }, __("Billing"));

      frm.add_custom_button(__("Charge to Room"), () => {
        frappe.prompt(
          [{ fieldname: "reservation", fieldtype: "Link", options: "Hotel Reservation", label: __("Checked-In Reservation"), reqd: 1, get_query: () => ({ filters: { status: "Checked In", company: frm.doc.company } }) }],
          (v) => frm.call("charge_to_room", v).then(() => frm.reload_doc()),
          __("Charge Order to Room Folio")
        );
      }, __("Billing"));

      frm.add_custom_button(__("Transfer Table"), () => {
        frappe.prompt(
          [{ fieldname: "new_table", fieldtype: "Link", options: "Restaurant Table", label: __("Target Table"), reqd: 1 }],
          (v) => frm.call("transfer_table", v).then(() => frm.reload_doc()),
          __("Transfer Table")
        );
      }, __("Actions"));
    }

    if (frm.doc.sales_invoice) {
      frm.add_custom_button(__("View Sales Invoice"), () => {
        frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice);
      });
    }
  },
});
