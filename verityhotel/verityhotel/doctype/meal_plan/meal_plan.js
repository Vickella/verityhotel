frappe.ui.form.on("Meal Plan", {
  refresh(frm) {
    if (frm.is_new()) return;

    frm.add_custom_button(__("New Subscription"), () => {
      frappe.new_doc("Meal Subscription", {
        company: frm.doc.company,
        meal_plan: frm.doc.name,
      });
    }).addClass("btn-primary");

    frm.add_custom_button(__("View Subscriptions"), () => {
      frappe.set_route("List", "Meal Subscription", { meal_plan: frm.doc.name });
    }, __("View"));
  },
});
