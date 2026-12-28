frappe.provide("verityhotel");

verityhotel.refresh_workspace_visibility = function () {
  // Dynamically refreshes workspace cards/shortcuts when settings change
  if (frappe.get_route()[0] === "Workspaces" && frappe.get_route()[1] === "VerityHotel") {
    frappe.workspace.reload();
  }
};
