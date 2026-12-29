frappe.ui.form.on("Item", {
  item_group(frm) {
    if (!frm.doc.item_group) return;
    frappe.db.get_value("Item Group", frm.doc.item_group, ["vh_is_menu_category", "vh_default_station"], (r) => {
      if (!r) return;
      if (r.vh_is_menu_category && !frm.doc.vh_is_menu_item) {
        frm.set_value("vh_is_menu_item", 1);
      }
      if (r.vh_default_station && !frm.doc.vh_preparation_station) {
        frm.set_value("vh_preparation_station", r.vh_default_station);
      }
    });
  },

  refresh(frm) {
    if (frm.doc.vh_is_menu_item && !frm.is_new()) {
      frm.add_custom_button(__("Calculate Meal Cost"), () => {
        frappe.call({
          method: "verityhotel.restaurant.menu.calculate_meal_cost",
          args: { item_code: frm.doc.name },
          callback(r) {
            if (r.message) {
              const m = r.message;
              frappe.msgprint({
                title: __("Meal Costing Summary"),
                message: `
                  <b>${__("Selling Price")}:</b> ${format_currency(m.selling_price)}<br>
                  <b>${__("Ingredient Cost")}:</b> ${format_currency(m.ingredient_cost)}<br>
                  <b>${__("Estimated Gross Profit")}:</b> ${format_currency(m.gross_profit)} (${m.gross_profit_margin_pct}%)<br>
                  <b>${__("Food Cost %")}:</b> ${m.food_cost_pct}%
                `,
              });
            }
          },
        });
      }, __("VerityHotel"));

      frm.add_custom_button(__("Configure Product Bundle"), () => {
        frappe.db.get_value("Product Bundle", { new_item_code: frm.doc.name }, "name", (r) => {
          if (r && r.name) {
            frappe.set_route("Form", "Product Bundle", r.name);
          } else {
            frappe.new_doc("Product Bundle", { new_item_code: frm.doc.name });
          }
        });
      }, __("VerityHotel"));

      frm.add_custom_button(__("Item Prices"), () => {
        frappe.set_route("List", "Item Price", { item_code: frm.doc.name });
      }, __("VerityHotel"));
    }
  },
});
