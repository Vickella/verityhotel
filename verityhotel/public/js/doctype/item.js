frappe.ui.form.on("Item", {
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
    }
  },
});
