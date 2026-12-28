frappe.pages["kitchen-display"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Kitchen Display System"),
		single_column: true,
	});

	let station = null;
	const station_field = page.add_field({
		label: __("Station"),
		fieldtype: "Link",
		fieldname: "station",
		options: "Preparation Station",
		change() {
			station = station_field.get_value();
			load_tickets();
		},
	});
	page.set_primary_action(__("Refresh"), () => load_tickets());

	const $board = $('<div class="row p-3"></div>').appendTo(page.body);

	function load_tickets() {
		frappe.call({
			method: "verityhotel.restaurant.kds.get_active_kots",
			args: { station },
			callback(r) {
				render_tickets(r.message || []);
			},
		});
	}

	function render_tickets(kots) {
		if (!kots.length) {
			$board.html(`<div class="col-12"><div class="alert alert-info">${__("No active kitchen tickets.")}</div></div>`);
			return;
		}
		const html = kots
			.map((k) => {
				const items_html = (k.items || [])
					.map((i) => `<li><b>${i.qty}x</b> ${frappe.utils.escape_html(i.item_name || i.item_code)} ${i.modifiers ? `<small class="text-muted">(${frappe.utils.escape_html(i.modifiers)})</small>` : ""}</li>`)
					.join("");
				const next_status = k.status === "New" ? "Preparing" : k.status === "Preparing" ? "Ready" : "Served";
				return `
				<div class="col-md-4 mb-3">
					<div class="card p-3">
						<div class="d-flex justify-content-between">
							<strong>${k.name}</strong>
							<span class="badge badge-warning">${k.status}</span>
						</div>
						<div class="small text-muted mb-2">${frappe.utils.escape_html(k.station_label || "")} | ${frappe.utils.escape_html(k.table || k.order_type || "")}</div>
						<ul class="pl-3 mb-3">${items_html}</ul>
						<button class="btn btn-sm btn-primary vh-kot-next" data-kot="${k.name}" data-next="${next_status}">${__("Mark")} ${next_status}</button>
					</div>
				</div>`;
			})
			.join("");
		$board.html(html);
		$board.find(".vh-kot-next").on("click", function () {
			const kot = $(this).data("kot");
			const next_status = $(this).data("next");
			frappe.call({
				method: "advance_status",
				doc: { doctype: "Kitchen Order Ticket", name: kot },
				args: { new_status: next_status },
				callback: () => load_tickets(),
			});
		});
	}

	load_tickets();
};
