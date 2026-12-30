(function () {
    "use strict";

    const state = {
        user: null,
        stations: [],
        bicycles: [],
        staff: [],
        tasks: [],
        pricing: null
    };

    function el(id) {
        return document.getElementById(id);
    }

    function option(value, label, selected) {
        return '<option value="' + Ebrms.esc(value) + '"' + (selected ? " selected" : "") + ">" + Ebrms.esc(label) + "</option>";
    }

    function priorityBadge(priority) {
        const cls = priority === "HIGH" ? "danger" : priority === "MEDIUM" ? "warn" : "neutral";
        return '<span class="badge ' + cls + '">' + Ebrms.esc(priority) + "</span>";
    }

    async function loadDashboard() {
        const data = await Ebrms.api("/admin/dashboard/summary");
        el("stat-total-users").textContent = data.totalUsers;
        el("stat-customers").textContent = data.customers;
        el("stat-staff").textContent = data.maintenanceStaff;
        el("stat-available-bikes").textContent = data.availableBicycles;
        el("stat-rented-bikes").textContent = data.rentedBicycles;
        el("stat-active-rentals").textContent = data.activeRentals;
        el("stat-payments").textContent = data.totalPayments;
        el("stat-payment-amount").textContent = Number(data.totalPaymentAmount || 0).toFixed(2);
        el("stat-open-tasks").textContent = data.openMaintenanceTasks;
    }

    async function loadStations() {
        state.stations = await Ebrms.api("/admin/stations");
        const stationRows = state.stations.map(function (station) {
            return "<tr>" +
                "<td>" + Ebrms.esc(station.name) + "</td>" +
                "<td>" + Ebrms.esc(station.address) + "</td>" +
                "<td>" + Ebrms.esc(station.capacity) + "</td>" +
                "<td>" + Ebrms.statusBadge(station.status) + "</td>" +
                '<td><div class="btn-row">' +
                '<button class="btn small secondary" type="button" data-edit-station="' + Ebrms.esc(station.id) + '">Edit</button>' +
                '<button class="btn small secondary" type="button" data-station-toggle="' + Ebrms.esc(station.id) + '" data-status="' + Ebrms.esc(station.status) + '">' +
                (station.status === "ACTIVE" ? "Deactivate" : "Activate") + "</button>" +
                "</div></td></tr>";
        }).join("");
        el("stations-container").innerHTML = state.stations.length
            ? '<div class="table-wrap"><table><thead><tr><th>Name</th><th>Address</th><th>Capacity</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + stationRows + "</tbody></table></div>"
            : '<div class="empty-state">No stations yet.</div>';

        Ebrms.fillSelect(el("bike-station-filter"), state.stations, "id", function (station) { return station.name; }, "All stations");
        Ebrms.fillSelect(el("bike-station"), state.stations, "id", function (station) { return station.name; }, "Select station");
    }

    async function loadBicycles() {
        const params = new URLSearchParams();
        if (el("bike-status-filter").value) {
            params.set("status", el("bike-status-filter").value);
        }
        if (el("bike-station-filter").value) {
            params.set("stationId", el("bike-station-filter").value);
        }
        const query = params.toString() ? "?" + params.toString() : "";
        const bicycles = await Ebrms.api("/admin/bicycles" + query);
        state.bicycles = bicycles;
        const rows = bicycles.map(function (bike) {
            const options = ["AVAILABLE", "RENTED", "MAINTENANCE", "UNAVAILABLE"].map(function (status) {
                return option(status, status, bike.status === status);
            }).join("");
            return "<tr>" +
                "<td><strong>" + Ebrms.esc(bike.code) + "</strong></td>" +
                "<td>" + Ebrms.esc(bike.model) + "</td>" +
                "<td>" + Ebrms.esc(bike.stationName) + "</td>" +
                '<td><select data-bike-status="' + Ebrms.esc(bike.id) + '" data-current="' + Ebrms.esc(bike.status) + '">' + options + "</select></td>" +
                '<td><button class="btn small secondary" type="button" data-edit-bike="' + Ebrms.esc(bike.id) + '">Edit</button></td>' +
                "</tr>";
        }).join("");
        el("bicycles-container").innerHTML = bicycles.length
            ? '<div class="table-wrap"><table><thead><tr><th>Code</th><th>Model</th><th>Station</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No bicycles match this filter.</div>';

        await loadBicycleOptions();
    }

    async function loadBicycleOptions() {
        const all = await Ebrms.api("/admin/bicycles");
        state.allBicycles = all;
        el("task-bicycle").innerHTML = '<option value="">Select bicycle</option>' + all.map(function (bike) {
            return option(bike.id, bike.code + " — " + bike.model + " (" + bike.status + ")");
        }).join("");
    }

    async function loadUsers() {
        const params = new URLSearchParams();
        if (el("user-role-filter").value) {
            params.set("role", el("user-role-filter").value);
        }
        if (el("user-status-filter").value) {
            params.set("status", el("user-status-filter").value);
        }
        const query = params.toString() ? "?" + params.toString() : "";
        const users = await Ebrms.api("/admin/users" + query);
        const rows = users.map(function (user) {
            const self = state.user && user.id === state.user.id;
            const action = self
                ? '<span class="muted small">Current account</span>'
                : '<button class="btn small secondary" type="button" data-user-toggle="' + Ebrms.esc(user.id) + '" data-status="' + Ebrms.esc(user.status) + '">' +
                  (user.status === "ACTIVE" ? "Disable" : "Enable") + "</button>";
            return "<tr>" +
                "<td><strong>" + Ebrms.esc(user.username) + "</strong></td>" +
                "<td>" + Ebrms.esc(user.fullName) + "</td>" +
                "<td>" + Ebrms.esc(user.email) + "</td>" +
                '<td><span class="badge neutral">' + Ebrms.esc(user.role) + "</span></td>" +
                "<td>" + Ebrms.statusBadge(user.status) + "</td>" +
                "<td>" + action + "</td>" +
                "</tr>";
        }).join("");
        el("users-container").innerHTML = users.length
            ? '<div class="table-wrap"><table><thead><tr><th>Username</th><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No users match this filter.</div>';

        await loadStaffOptions();
    }

    async function loadStaffOptions() {
        state.staff = await Ebrms.api("/admin/users?role=MAINTENANCE_STAFF");
        el("task-staff").innerHTML = '<option value="">Unassigned</option>' + state.staff.map(function (staff) {
            return option(staff.id, staff.fullName + " (" + staff.username + ")");
        }).join("");
    }

    async function loadRentals() {
        const status = el("rental-status-filter").value;
        const query = status ? "?status=" + encodeURIComponent(status) : "";
        const rentals = await Ebrms.api("/admin/rentals" + query);
        const rows = rentals.map(function (rental) {
            return "<tr>" +
                "<td>#" + Ebrms.esc(rental.id) + "</td>" +
                "<td>" + Ebrms.esc(rental.customerUsername) + "</td>" +
                "<td>" + Ebrms.esc(rental.bicycleCode) + "</td>" +
                "<td>" + Ebrms.esc(rental.startStationName) + "</td>" +
                "<td>" + (rental.endStationName ? Ebrms.esc(rental.endStationName) : "—") + "</td>" +
                "<td>" + Ebrms.esc(Ebrms.date(rental.startTime)) + "</td>" +
                "<td>" + Ebrms.statusBadge(rental.status) + "</td>" +
                "<td>" + (rental.totalFee != null ? Ebrms.money(rental.totalFee) : "—") + "</td>" +
                "</tr>";
        }).join("");
        el("rentals-container").innerHTML = rentals.length
            ? '<div class="table-wrap"><table><thead><tr><th>ID</th><th>Customer</th><th>Bicycle</th><th>Start</th><th>End</th><th>Started</th><th>Status</th><th>Fee</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No rentals match this filter.</div>';
    }

    async function loadPayments() {
        const payments = await Ebrms.api("/admin/payments");
        const rows = payments.map(function (payment) {
            return "<tr>" +
                "<td>#" + Ebrms.esc(payment.id) + "</td>" +
                "<td>#" + Ebrms.esc(payment.rentalId) + "</td>" +
                "<td>" + Ebrms.esc(payment.customerUsername) + "</td>" +
                "<td>" + Ebrms.money(payment.amount) + "</td>" +
                "<td>" + Ebrms.statusBadge(payment.status) + "</td>" +
                "<td>" + Ebrms.esc(Ebrms.date(payment.paidAt)) + "</td>" +
                "</tr>";
        }).join("");
        el("payments-container").innerHTML = payments.length
            ? '<div class="table-wrap"><table><thead><tr><th>ID</th><th>Rental</th><th>Customer</th><th>Amount</th><th>Status</th><th>Paid at</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No payments yet.</div>';
    }

    async function loadPricing() {
        const current = await Ebrms.api("/admin/pricing/current");
        state.pricing = current;
        el("pricing-current").innerHTML =
            '<div class="stack">' +
            '<div><span class="muted small">Base price</span><div><strong>' + Ebrms.money(current.basePrice) + "</strong></div></div>" +
            '<div><span class="muted small">Base duration</span><div><strong>' + Ebrms.esc(current.baseDurationSeconds) + " seconds</strong></div></div>" +
            '<div><span class="muted small">Minimum charge</span><div><strong>' + Ebrms.money(current.minimumCharge) + (current.minimumChargeEnabled ? " (enabled)" : " (disabled)") + "</strong></div></div>" +
            '<div><span class="muted small">Currency / rounding</span><div><strong>' + Ebrms.esc(current.currency) + " / " + Ebrms.esc(current.roundingMode) + "</strong> <span class=\"muted small\">displayed as " + Ebrms.esc(current.currencyLabel) + "</span></div></div>" +
            '<div><span class="muted small">Effective from</span><div>' + Ebrms.esc(Ebrms.date(current.effectiveFrom)) + "</div></div>" +
            '<div><span class="muted small">Created by</span><div>' + Ebrms.esc(current.createdBy.fullName) + " (" + Ebrms.esc(current.createdBy.username) + ")</div></div>" +
            "</div>";

        el("price-base").value = current.basePrice;
        el("price-duration").value = current.baseDurationSeconds;
        el("price-minimum").value = current.minimumCharge;
        el("price-minimum-enabled").value = String(current.minimumChargeEnabled);

        const history = await Ebrms.api("/admin/pricing/history?page=0&size=50");
        const rows = history.items.map(function (item) {
            return "<tr>" +
                "<td>#" + Ebrms.esc(item.id) + "</td>" +
                "<td>" + Ebrms.money(item.basePrice) + "</td>" +
                "<td>" + Ebrms.esc(item.baseDurationSeconds) + " s</td>" +
                "<td>" + Ebrms.money(item.minimumCharge) + "</td>" +
                "<td>" + Ebrms.statusBadge(item.active ? "ACTIVE" : "INACTIVE") + "</td>" +
                "<td>" + Ebrms.esc(Ebrms.date(item.effectiveFrom)) + "</td>" +
                "<td>" + Ebrms.esc(Ebrms.date(item.effectiveTo)) + "</td>" +
                "<td>" + Ebrms.esc(item.createdBy.fullName) + "</td>" +
                "</tr>";
        }).join("");
        el("pricing-history-container").innerHTML = history.items.length
            ? '<div class="table-wrap"><table><thead><tr><th>ID</th><th>Base price</th><th>Duration</th><th>Minimum</th><th>Status</th><th>Effective from</th><th>Effective to</th><th>Created by</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No pricing history.</div>';
    }

    async function loadMaintenance() {
        const status = el("task-status-filter").value;
        const query = status ? "?status=" + encodeURIComponent(status) : "";
        state.tasks = await Ebrms.api("/admin/maintenance/tasks" + query);
        const rows = state.tasks.map(function (task) {
            const statusControl = task.status === "RESOLVED"
                ? Ebrms.statusBadge(task.status)
                : '<select data-task-status="' + Ebrms.esc(task.id) + '" data-current="' + Ebrms.esc(task.status) + '">' +
                  ["OPEN", "IN_PROGRESS", "RESOLVED"].map(function (value) {
                      return option(value, value, task.status === value);
                  }).join("") + "</select>";
            return "<tr>" +
                "<td><strong>" + Ebrms.esc(task.bicycleCode) + "</strong></td>" +
                "<td>" + Ebrms.esc(task.description) + "</td>" +
                "<td>" + priorityBadge(task.priority) + "</td>" +
                "<td>" + (task.assignedStaffName ? Ebrms.esc(task.assignedStaffName) : '<span class="muted">Unassigned</span>') + "</td>" +
                "<td>" + statusControl + "</td>" +
                '<td><button class="btn small secondary" type="button" data-assign-task="' + Ebrms.esc(task.id) + '">Assign</button></td>' +
                "</tr>";
        }).join("");
        el("tasks-container").innerHTML = state.tasks.length
            ? '<div class="table-wrap"><table><thead><tr><th>Bicycle</th><th>Description</th><th>Priority</th><th>Assigned</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No maintenance tasks match this filter.</div>';

        await loadStaffOptions();
        await loadBicycleOptions();
    }

    function editStation(station) {
        const body = document.createElement("div");
        body.className = "form-grid";
        body.innerHTML =
            '<div class="field"><label>Name</label><input id="edit-station-name" value="' + Ebrms.esc(station.name) + '" maxlength="100"></div>' +
            '<div class="field"><label>Address</label><input id="edit-station-address" value="' + Ebrms.esc(station.address) + '" maxlength="255"></div>' +
            '<div class="field"><label>Capacity</label><input id="edit-station-capacity" type="number" min="1" value="' + Ebrms.esc(station.capacity) + '"></div>';
        Ebrms.openModal({
            title: "Edit station",
            body: body,
            confirmLabel: "Save",
            onConfirm: async function () {
                await Ebrms.api("/admin/stations/" + station.id, {
                    method: "PUT",
                    body: {
                        name: el("edit-station-name").value.trim(),
                        address: el("edit-station-address").value.trim(),
                        capacity: Number(el("edit-station-capacity").value)
                    }
                });
                await loadStations();
                await loadBicycles();
                Ebrms.toast("Station updated.");
            }
        });
    }

    function editBicycle(bicycle) {
        const body = document.createElement("div");
        body.className = "form-grid";
        const stationOptions = state.stations.map(function (station) {
            return option(station.id, station.name, String(station.id) === String(bicycle.stationId));
        }).join("");
        body.innerHTML =
            '<div class="field"><label>Code</label><input id="edit-bike-code" value="' + Ebrms.esc(bicycle.code) + '" maxlength="50"></div>' +
            '<div class="field"><label>Model</label><input id="edit-bike-model" value="' + Ebrms.esc(bicycle.model) + '" maxlength="100"></div>' +
            '<div class="field"><label>Station</label><select id="edit-bike-station">' + stationOptions + "</select></div>";
        Ebrms.openModal({
            title: "Edit bicycle",
            body: body,
            confirmLabel: "Save",
            onConfirm: async function () {
                await Ebrms.api("/admin/bicycles/" + bicycle.id, {
                    method: "PUT",
                    body: {
                        code: el("edit-bike-code").value.trim(),
                        model: el("edit-bike-model").value.trim(),
                        stationId: Number(el("edit-bike-station").value)
                    }
                });
                await loadBicycles();
                Ebrms.toast("Bicycle updated.");
            }
        });
    }

    function assignTask(task) {
        const body = document.createElement("div");
        body.className = "form-grid";
        const staffOptions = state.staff.map(function (staff) {
            return option(staff.id, staff.fullName + " (" + staff.username + ")");
        }).join("");
        body.innerHTML = '<div class="field"><label>Assigned staff</label><select id="assign-staff">' + staffOptions + "</select></div>";
        Ebrms.openModal({
            title: "Assign task",
            body: body,
            confirmLabel: "Assign",
            onConfirm: async function () {
                await Ebrms.api("/admin/maintenance/tasks/" + task.id, {
                    method: "PUT",
                    body: { assignedStaffId: Number(el("assign-staff").value) }
                });
                await loadMaintenance();
                Ebrms.toast("Task assigned.");
            }
        });
    }

    function resolveTask(task) {
        const body = document.createElement("div");
        body.className = "form-grid";
        body.innerHTML = '<div class="field"><label>Resolution notes</label><textarea id="resolve-notes" maxlength="1000" required></textarea></div>';
        Ebrms.openModal({
            title: "Resolve task",
            body: body,
            confirmLabel: "Resolve",
            onCancel: function () {
                loadMaintenance().catch(function () {});
            },
            onConfirm: async function () {
                const notes = el("resolve-notes").value.trim();
                if (!notes) {
                    throw new Error("Resolution notes are required.");
                }
                await Ebrms.api("/maintenance/tasks/" + task.id + "/status", {
                    method: "PUT",
                    body: { status: "RESOLVED", resolutionNotes: notes }
                });
                await loadMaintenance();
                Ebrms.toast("Task resolved.");
            }
        });
    }

    async function boot() {
        state.user = await Ebrms.guard("ADMIN");
        if (!state.user) {
            return;
        }
        Ebrms.setUserChip(state.user);
        Ebrms.initNav();

        el("refresh-users").addEventListener("click", loadUsers);
        el("user-role-filter").addEventListener("change", loadUsers);
        el("user-status-filter").addEventListener("change", loadUsers);
        el("refresh-bikes").addEventListener("click", loadBicycles);
        el("bike-status-filter").addEventListener("change", loadBicycles);
        el("bike-station-filter").addEventListener("change", loadBicycles);
        el("refresh-rentals").addEventListener("click", loadRentals);
        el("rental-status-filter").addEventListener("change", loadRentals);
        el("refresh-tasks").addEventListener("click", loadMaintenance);
        el("task-status-filter").addEventListener("change", loadMaintenance);

        el("staff-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await Ebrms.api("/admin/users/maintenance-staff", {
                    method: "POST",
                    body: {
                        username: el("staff-username").value.trim(),
                        fullName: el("staff-full-name").value.trim(),
                        email: el("staff-email").value.trim(),
                        phone: el("staff-phone").value.trim(),
                        password: el("staff-password").value
                    }
                });
                event.target.reset();
                await loadUsers();
                Ebrms.toast("Maintenance staff account created.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("station-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await Ebrms.api("/admin/stations", {
                    method: "POST",
                    body: {
                        name: el("station-name").value.trim(),
                        address: el("station-address").value.trim(),
                        capacity: Number(el("station-capacity").value)
                    }
                });
                event.target.reset();
                await loadStations();
                await loadBicycles();
                Ebrms.toast("Station created.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("bike-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await Ebrms.api("/admin/bicycles", {
                    method: "POST",
                    body: {
                        code: el("bike-code").value.trim(),
                        model: el("bike-model").value.trim(),
                        stationId: Number(el("bike-station").value)
                    }
                });
                event.target.reset();
                await loadBicycles();
                Ebrms.toast("Bicycle added.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("pricing-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await Ebrms.api("/admin/pricing", {
                    method: "POST",
                    body: {
                        basePrice: Number(el("price-base").value),
                        baseDurationSeconds: Number(el("price-duration").value),
                        minimumCharge: Number(el("price-minimum").value),
                        minimumChargeEnabled: el("price-minimum-enabled").value === "true",
                        currency: "CNY",
                        roundingMode: "HALF_UP"
                    }
                });
                await loadPricing();
                Ebrms.toast("New pricing activated.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("task-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                const staffValue = el("task-staff").value;
                await Ebrms.api("/admin/maintenance/tasks", {
                    method: "POST",
                    body: {
                        bicycleId: Number(el("task-bicycle").value),
                        assignedStaffId: staffValue ? Number(staffValue) : null,
                        description: el("task-description").value.trim(),
                        priority: el("task-priority").value
                    }
                });
                event.target.reset();
                await loadMaintenance();
                Ebrms.toast("Maintenance task created.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("users-container").addEventListener("click", async function (event) {
            const button = event.target.closest("[data-user-toggle]");
            if (!button) {
                return;
            }
            try {
                await Ebrms.api("/admin/users/" + button.dataset.userToggle + "/status", {
                    method: "PATCH",
                    body: { status: button.dataset.status === "ACTIVE" ? "DISABLED" : "ACTIVE" }
                });
                await loadUsers();
                Ebrms.toast("User status updated.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("stations-container").addEventListener("click", async function (event) {
            const edit = event.target.closest("[data-edit-station]");
            if (edit) {
                const station = state.stations.find(function (item) { return String(item.id) === String(edit.dataset.editStation); });
                if (station) {
                    editStation(station);
                }
                return;
            }
            const toggle = event.target.closest("[data-station-toggle]");
            if (toggle) {
                try {
                    await Ebrms.api("/admin/stations/" + toggle.dataset.stationToggle + "/status", {
                        method: "PATCH",
                        body: { status: toggle.dataset.status === "ACTIVE" ? "INACTIVE" : "ACTIVE" }
                    });
                    await loadStations();
                    await loadBicycles();
                    Ebrms.toast("Station status updated.");
                } catch (error) {
                    Ebrms.toast(error.message, "error");
                }
            }
        });

        el("bicycles-container").addEventListener("click", function (event) {
            const edit = event.target.closest("[data-edit-bike]");
            if (edit) {
                const bicycle = state.bicycles.find(function (item) { return String(item.id) === String(edit.dataset.editBike); });
                if (bicycle) {
                    editBicycle(bicycle);
                }
            }
        });

        el("bicycles-container").addEventListener("change", async function (event) {
            const select = event.target.closest("[data-bike-status]");
            if (!select) {
                return;
            }
            try {
                await Ebrms.api("/admin/bicycles/" + select.dataset.bikeStatus + "/status", {
                    method: "PATCH",
                    body: { status: select.value }
                });
                await loadBicycles();
                Ebrms.toast("Bicycle status updated.");
            } catch (error) {
                select.value = select.dataset.current;
                Ebrms.toast(error.message, "error");
            }
        });

        el("tasks-container").addEventListener("click", function (event) {
            const assign = event.target.closest("[data-assign-task]");
            if (assign) {
                const task = state.tasks.find(function (item) { return String(item.id) === String(assign.dataset.assignTask); });
                if (task) {
                    assignTask(task);
                }
            }
        });

        el("tasks-container").addEventListener("change", async function (event) {
            const select = event.target.closest("[data-task-status]");
            if (!select) {
                return;
            }
            const task = state.tasks.find(function (item) { return String(item.id) === String(select.dataset.taskStatus); });
            if (!task) {
                return;
            }
            if (select.value === "RESOLVED") {
                resolveTask(task);
                return;
            }
            try {
                await Ebrms.api("/maintenance/tasks/" + task.id + "/status", {
                    method: "PUT",
                    body: { status: select.value }
                });
                await loadMaintenance();
                Ebrms.toast("Task status updated.");
            } catch (error) {
                select.value = select.dataset.current;
                Ebrms.toast(error.message, "error");
            }
        });

        try {
            await loadStations();
            await Promise.all([loadDashboard(), loadUsers(), loadBicycles(), loadRentals(), loadPayments(), loadPricing()]);
            await loadMaintenance();
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    boot();
})();
