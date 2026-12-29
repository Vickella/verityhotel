frappe.pages["front-desk"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Front Desk"),
		single_column: true,
	});

	let selected_property = null;
	const property_field = page.add_field({
		label: __("Property"),
		fieldtype: "Link",
		fieldname: "property",
		options: "Hospitality Property",
		change() {
			selected_property = property_field.get_value();
			load_dashboard();
		},
	});

	page.set_primary_action(__("New Reservation"), () => frappe.new_doc("Hotel Reservation"));
	page.add_inner_button(__("Run Night Audit"), () => {
		if (!selected_property) {
			frappe.msgprint(__("Please select a Property first."));
			return;
		}
		frappe.prompt(
			[{ fieldname: "business_date", fieldtype: "Date", label: __("Business Date"), reqd: 1, default: frappe.datetime.get_today() }],
			(v) => {
				frappe.db.get_value("Hospitality Property", selected_property, "company", (r) => {
					const na_name = `NA-${selected_property}-${v.business_date}`;
					frappe.db.exists("Night Audit", na_name).then((exists) => {
						if (exists) {
							frappe.set_route("Form", "Night Audit", na_name);
						} else {
							frappe.call({
								method: "frappe.client.insert",
								args: {
									doc: {
										doctype: "Night Audit",
										company: r && r.company,
										property: selected_property,
										business_date: v.business_date,
									},
								},
								callback(res) {
									if (res.message) {
										frappe.call({
											method: "run_audit",
											doc: res.message,
											callback() {
												frappe.show_alert({ message: __("Night Audit completed for {0}", [v.business_date]), indicator: "green" });
												frappe.set_route("Form", "Night Audit", res.message.name);
											},
										});
									}
								},
							});
						}
					});
				});
			},
			__("Run Night Audit")
		);
	});
	page.add_inner_button(__("Refresh"), () => load_dashboard());

	const $container = $('<div class="vh-front-desk p-3"></div>').appendTo(page.body);

	function load_dashboard() {
		frappe.call({
			method: "verityhotel.accommodation.front_desk.get_front_desk_dashboard",
			args: { property_name: selected_property },
			callback(r) {
				const data = r.message || {};
				if (!selected_property && data.property) {
					selected_property = data.property;
					property_field.set_value(data.property);
				}
				render_dashboard(data);
			},
		});
	}

	function render_dashboard(data) {
		if (!data.property) {
			$container.html(`<div class="alert alert-info">${__("No active Hospitality Property configured.")}</div>`);
			return;
		}
		const k = data.kpis || {};
		const kpi_html = `
			<div class="row mb-4">
				${kpi_card(__("Available Rooms"), k.available_rooms, "text-success")}
				${kpi_card(__("Occupied Rooms"), k.occupied_rooms, "text-danger")}
				${kpi_card(__("Today Arrivals"), k.arrivals_today, "text-primary")}
				${kpi_card(__("Today Departures"), k.departures_today, "text-warning")}
				${kpi_card(__("Needs Cleaning"), k.dirty_rooms, "text-muted")}
				${kpi_card(__("Open Balances"), format_currency(k.outstanding_balances || 0), "text-dark")}
			</div>
		`;

		const rooms_html = (data.rooms || [])
			.map(
				(rm) => `
			<div class="col-md-3 col-sm-6 mb-3">
				<div class="card vh-room-card p-3" data-room="${rm.name}" style="cursor:pointer;border-left:4px solid ${status_color(rm.operational_status)};">
					<div class="d-flex justify-content-between">
						<strong>${frappe.utils.escape_html(rm.room_number)}</strong>
						<span class="badge badge-light">${frappe.utils.escape_html(rm.operational_status)}</span>
					</div>
					<div class="text-muted small">${frappe.utils.escape_html(rm.room_type)}</div>
					<div class="mt-2 small">HK: <b>${frappe.utils.escape_html(rm.housekeeping_status)}</b></div>
				</div>
			</div>`
			)
			.join("");

		const arrivals_html = render_res_table(__("Today's Arrivals"), data.arrivals || [], "check-in");
		const departures_html = render_res_table(__("Today's Departures"), data.departures || [], "check-out");

		$container.html(`
			${kpi_html}
			<h5 class="mb-3">${__("Room Board")}</h5>
			<div class="row mb-4">${rooms_html}</div>
			<div class="row">
				<div class="col-md-6">${arrivals_html}</div>
				<div class="col-md-6">${departures_html}</div>
			</div>
		`);

		$container.find(".vh-room-card").on("click", function () {
			frappe.set_route("Form", "Hotel Room", $(this).data("room"));
		});
		$container.find(".vh-action-checkin").on("click", function () {
			const res = $(this).data("res");
			frappe.call({
				method: "check_in_reservation",
				doc: { doctype: "Hotel Reservation", name: res },
				callback: () => {
					frappe.show_alert({ message: __("Checked In"), indicator: "green" });
					load_dashboard();
				},
			});
		});
		$container.find(".vh-action-checkout").on("click", function () {
			const res = $(this).data("res");
			frappe.call({
				method: "check_out_reservation",
				doc: { doctype: "Hotel Reservation", name: res },
				callback: () => {
					frappe.show_alert({ message: __("Checked Out"), indicator: "green" });
					load_dashboard();
				},
			});
		});
	}

	function kpi_card(label, val, cls) {
		return `<div class="col-md-2 col-4"><div class="card p-2 text-center"><div class="small text-muted">${label}</div><div class="h4 mb-0 ${cls}">${val ?? 0}</div></div></div>`;
	}

	function status_color(s) {
		if (s === "Available") return "#16a34a";
		if (s === "Occupied") return "#dc2626";
		if (s === "Reserved") return "#2563eb";
		return "#6b7280";
	}

	function render_res_table(title, rows, action_type) {
		const body = rows.length
			? rows
					.map(
						(r) => `<tr>
				<td><a href="/app/hotel-reservation/${r.name}">${r.name}</a></td>
				<td>${frappe.utils.escape_html(r.customer)}</td>
				<td>${r.status}</td>
				<td><button class="btn btn-xs btn-primary ${action_type === "check-in" ? "vh-action-checkin" : "vh-action-checkout"}" data-res="${r.name}">${action_type === "check-in" ? __("Check In") : __("Check Out")}</button></td>
			</tr>`
					)
					.join("")
			: `<tr><td colspan="4" class="text-muted text-center">${__("None")}</td></tr>`;

		return `<div class="card p-3"><h6>${title}</h6><table class="table table-sm mb-0"><thead><tr><th>${__("Reservation")}</th><th>${__("Customer")}</th><th>${__("Status")}</th><th></th></tr></thead><tbody>${body}</tbody></table></div>`;
	}

	load_dashboard();
};
