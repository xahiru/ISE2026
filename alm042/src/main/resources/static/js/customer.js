(function () {
    "use strict";

    const state = {
        user: null,
        stations: [],
        rentals: [],
        bikes: []
    };

    function element(id) {
        return document.getElementById(id);
    }

    async function loadStations() {
        state.stations = await Ebrms.api("/stations");
        const filter = element("station-filter");
        if (filter) {
            Ebrms.fillSelect(filter, state.stations, "id", function (station) { return station.name; }, "All stations");
        }
    }

    async function loadDashboard() {
        try {
            const results = await Promise.all([
                Ebrms.api("/bicycles/available"),
                Ebrms.api("/rentals/me"),
                Ebrms.api("/payments/me")
            ]);
            const bikes = results[0];
            const rentals = results[1];
            const payments = results[2];
            element("stat-available").textContent = bikes.length;
            element("stat-active-rentals").textContent = rentals.filter(function (rental) { return rental.status === "ACTIVE"; }).length;
            element("stat-payments").textContent = payments.length;
            const total = payments.reduce(function (sum, payment) { return sum + Number(payment.amount || 0); }, 0);
            element("stat-total-paid").textContent = total.toFixed(2);
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    async function loadBikes() {
        const stationId = element("station-filter").value;
        const query = stationId ? "?stationId=" + encodeURIComponent(stationId) : "";
        try {
            state.bikes = await Ebrms.api("/bicycles/available" + query);
            const container = element("bike-list");
            if (!state.bikes.length) {
                container.innerHTML = '<div class="empty-state">No available bicycles for this filter.</div>';
                return;
            }
            container.innerHTML = state.bikes.map(function (bike) {
                return '<article class="bike-card">' +
                    '<div class="inline"><span class="bike-icon">◉</span><span class="bike-code">' + Ebrms.esc(bike.code) + '</span></div>' +
                    '<div class="bike-meta"><span>Model: ' + Ebrms.esc(bike.model) + '</span><span>Station: ' + Ebrms.esc(bike.stationName) + '</span></div>' +
                    '<button class="btn" type="button" data-unlock="' + Ebrms.esc(bike.id) + '">Simulate QR unlock</button>' +
                    '</article>';
            }).join("");
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    function unlock(bikeId) {
        const bike = state.bikes.find(function (item) { return String(item.id) === String(bikeId); });
        if (!bike) {
            return;
        }
        const body = document.createElement("div");
        const qrBox = document.createElement("div");
        qrBox.className = "qr-box";
        qrBox.appendChild(Ebrms.qrGrid(bike.code));
        const note = document.createElement("p");
        note.className = "small muted";
        note.textContent = "Simulated QR unlock for " + bike.code + " at " + bike.stationName + ".";
        body.appendChild(qrBox);
        body.appendChild(note);

        Ebrms.openModal({
            title: "Unlock bicycle",
            body: body,
            confirmLabel: "Confirm unlock",
            onConfirm: async function () {
                await Ebrms.api("/rentals", { method: "POST", body: { bicycleId: bike.id } });
                Ebrms.toast("Rental started for " + bike.code + ".");
                await Promise.all([loadDashboard(), loadBikes(), loadRentals()]);
            }
        });
    }

    async function loadRentals() {
        try {
            state.rentals = await Ebrms.api("/rentals/me");
            const container = element("rentals-container");
            if (!state.rentals.length) {
                container.innerHTML = '<div class="empty-state">You have no rentals yet.</div>';
                return;
            }
            const rows = state.rentals.map(function (rental) {
                const action = rental.status === "ACTIVE"
                    ? '<button class="btn small" type="button" data-return="' + Ebrms.esc(rental.id) + '">Return</button>'
                    : '<span class="muted small">—</span>';
                return '<tr>' +
                    '<td><strong>' + Ebrms.esc(rental.bicycleCode) + '</strong></td>' +
                    '<td>' + Ebrms.esc(rental.startStationName) + '</td>' +
                    '<td>' + Ebrms.esc(Ebrms.date(rental.startTime)) + '</td>' +
                    '<td>' + (rental.endStationName ? Ebrms.esc(rental.endStationName) : '—') + '</td>' +
                    '<td>' + Ebrms.statusBadge(rental.status) + '</td>' +
                    '<td>' + (rental.totalFee != null ? Ebrms.money(rental.totalFee) : '—') + '</td>' +
                    '<td>' + action + '</td>' +
                    '</tr>';
            }).join("");
            container.innerHTML = '<div class="table-wrap"><table><thead><tr>' +
                '<th>Bicycle</th><th>Start station</th><th>Started</th><th>Return station</th><th>Status</th><th>Fee</th><th>Action</th>' +
                '</tr></thead><tbody>' + rows + '</tbody></table></div>';
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    function returnRental(rentalId) {
        const rental = state.rentals.find(function (item) { return String(item.id) === String(rentalId); });
        if (!rental) {
            return;
        }
        const body = document.createElement("div");
        const intro = document.createElement("p");
        intro.className = "small muted";
        intro.textContent = "Choose the station where you are returning " + rental.bicycleCode + ". Payment is simulated.";
        const field = document.createElement("div");
        field.className = "field";
        const label = document.createElement("label");
        label.textContent = "Return station";
        const select = document.createElement("select");
        label.setAttribute("for", "return-station");
        select.id = "return-station";
        state.stations.forEach(function (station) {
            const option = document.createElement("option");
            option.value = station.id;
            option.textContent = station.name;
            select.appendChild(option);
        });
        field.appendChild(label);
        field.appendChild(select);
        body.appendChild(intro);
        body.appendChild(field);

        Ebrms.openModal({
            title: "Return bicycle",
            body: body,
            confirmLabel: "Return and simulate payment",
            onConfirm: async function () {
                if (!select.value) {
                    throw new Error("Select a return station.");
                }
                const result = await Ebrms.api("/rentals/" + rental.id + "/return", {
                    method: "POST",
                    body: { returnStationId: Number(select.value) }
                });
                await Promise.all([loadDashboard(), loadBikes(), loadRentals(), loadPayments()]);
                Ebrms.toast("Payment complete: " + Ebrms.money(result.totalFee) + ".");
            }
        });
    }

    async function loadPayments() {
        try {
            const payments = await Ebrms.api("/payments/me");
            const container = element("payments-container");
            if (!payments.length) {
                container.innerHTML = '<div class="empty-state">No payments yet.</div>';
                return;
            }
            const rows = payments.map(function (payment) {
                return '<tr>' +
                    '<td>#' + Ebrms.esc(payment.id) + '</td>' +
                    '<td>Rental #' + Ebrms.esc(payment.rentalId) + '</td>' +
                    '<td>' + Ebrms.money(payment.amount) + '</td>' +
                    '<td>' + Ebrms.statusBadge(payment.status) + '</td>' +
                    '<td>' + Ebrms.esc(Ebrms.date(payment.paidAt)) + '</td>' +
                    '</tr>';
            }).join("");
            container.innerHTML = '<div class="table-wrap"><table><thead><tr>' +
                '<th>Payment</th><th>Rental</th><th>Amount</th><th>Status</th><th>Paid at</th>' +
                '</tr></thead><tbody>' + rows + '</tbody></table></div>';
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    async function boot() {
        state.user = await Ebrms.guard("CUSTOMER");
        if (!state.user) {
            return;
        }
        Ebrms.setUserChip(state.user);
        Ebrms.initNav();
        Ebrms.initProfile(state.user);

        element("refresh-bikes").addEventListener("click", loadBikes);
        element("station-filter").addEventListener("change", loadBikes);
        element("bike-list").addEventListener("click", function (event) {
            const button = event.target.closest("[data-unlock]");
            if (button) {
                unlock(button.dataset.unlock);
            }
        });
        element("rentals-container").addEventListener("click", function (event) {
            const button = event.target.closest("[data-return]");
            if (button) {
                returnRental(button.dataset.return);
            }
        });

        try {
            await loadStations();
            await Promise.all([loadDashboard(), loadBikes(), loadRentals(), loadPayments()]);
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    boot();
})();
