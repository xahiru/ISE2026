(function () {
    "use strict";

    const state = {
        user: null,
        tasks: [],
        history: [],
        bicycles: []
    };

    function el(id) {
        return document.getElementById(id);
    }

    function priorityBadge(priority) {
        const cls = priority === "HIGH" ? "danger" : priority === "MEDIUM" ? "warn" : "neutral";
        return '<span class="badge ' + cls + '">' + Ebrms.esc(priority) + "</span>";
    }

    async function loadDashboard() {
        const results = await Promise.all([
            Ebrms.api("/maintenance/tasks/me"),
            Ebrms.api("/maintenance/tasks/me/history")
        ]);
        state.tasks = results[0];
        state.history = results[1];
        el("stat-open").textContent = state.tasks.filter(function (task) { return task.status === "OPEN"; }).length;
        el("stat-progress").textContent = state.tasks.filter(function (task) { return task.status === "IN_PROGRESS"; }).length;
        el("stat-resolved").textContent = state.history.length;
    }

    async function loadTasks() {
        state.tasks = await Ebrms.api("/maintenance/tasks/me");
        const rows = state.tasks.map(function (task) {
            const action = task.status === "OPEN"
                ? '<button class="btn small" type="button" data-start-task="' + Ebrms.esc(task.id) + '">Start</button>'
                : '<button class="btn small" type="button" data-resolve-task="' + Ebrms.esc(task.id) + '">Resolve</button>';
            return "<tr>" +
                "<td><strong>" + Ebrms.esc(task.bicycleCode) + "</strong></td>" +
                "<td>" + Ebrms.esc(task.description) + "</td>" +
                "<td>" + priorityBadge(task.priority) + "</td>" +
                "<td>" + Ebrms.statusBadge(task.status) + "</td>" +
                "<td>" + action + "</td>" +
                "</tr>";
        }).join("");
        el("tasks-container").innerHTML = state.tasks.length
            ? '<div class="table-wrap"><table><thead><tr><th>Bicycle</th><th>Description</th><th>Priority</th><th>Status</th><th>Action</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No assigned open or in-progress tasks.</div>';
    }

    async function loadHistory() {
        state.history = await Ebrms.api("/maintenance/tasks/me/history");
        const rows = state.history.map(function (task) {
            return "<tr>" +
                "<td><strong>" + Ebrms.esc(task.bicycleCode) + "</strong></td>" +
                "<td>" + Ebrms.esc(task.description) + "</td>" +
                "<td>" + priorityBadge(task.priority) + "</td>" +
                "<td>" + Ebrms.esc(Ebrms.date(task.resolvedAt)) + "</td>" +
                "<td>" + Ebrms.esc(task.resolutionNotes || "—") + "</td>" +
                "</tr>";
        }).join("");
        el("history-container").innerHTML = state.history.length
            ? '<div class="table-wrap"><table><thead><tr><th>Bicycle</th><th>Description</th><th>Priority</th><th>Resolved at</th><th>Notes</th></tr></thead><tbody>' + rows + "</tbody></table></div>"
            : '<div class="empty-state">No resolved tasks yet.</div>';
    }

    async function loadBicycles() {
        state.bicycles = await Ebrms.api("/maintenance/bicycles");
        el("report-bicycle").innerHTML = '<option value="">Select bicycle</option>' + state.bicycles.map(function (bike) {
            return '<option value="' + Ebrms.esc(bike.id) + '">' + Ebrms.esc(bike.code + " — " + bike.model + " (" + bike.status + ")") + "</option>";
        }).join("");
    }

    async function refreshAll() {
        await Promise.all([loadDashboard(), loadTasks(), loadHistory(), loadBicycles()]);
    }

    function resolveTask(task) {
        const body = document.createElement("div");
        body.className = "form-grid";
        body.innerHTML = '<div class="field"><label>Resolution notes</label><textarea id="staff-resolve-notes" maxlength="1000" required></textarea></div>';
        Ebrms.openModal({
            title: "Resolve task",
            body: body,
            confirmLabel: "Resolve",
            onConfirm: async function () {
                const notes = el("staff-resolve-notes").value.trim();
                if (!notes) {
                    throw new Error("Resolution notes are required.");
                }
                await Ebrms.api("/maintenance/tasks/" + task.id + "/status", {
                    method: "PUT",
                    body: { status: "RESOLVED", resolutionNotes: notes }
                });
                await refreshAll();
                Ebrms.toast("Task resolved.");
            }
        });
    }

    async function boot() {
        state.user = await Ebrms.guard("MAINTENANCE_STAFF");
        if (!state.user) {
            return;
        }
        Ebrms.setUserChip(state.user);
        Ebrms.initNav();
        Ebrms.initProfile(state.user);

        el("report-form").addEventListener("submit", async function (event) {
            event.preventDefault();
            try {
                await Ebrms.api("/maintenance/reports", {
                    method: "POST",
                    body: {
                        bicycleId: Number(el("report-bicycle").value),
                        description: el("report-description").value.trim(),
                        priority: el("report-priority").value
                    }
                });
                event.target.reset();
                await refreshAll();
                Ebrms.toast("Bicycle problem reported.");
            } catch (error) {
                Ebrms.toast(error.message, "error");
            }
        });

        el("tasks-container").addEventListener("click", async function (event) {
            const start = event.target.closest("[data-start-task]");
            if (start) {
                try {
                    await Ebrms.api("/maintenance/tasks/" + start.dataset.startTask + "/status", {
                        method: "PUT",
                        body: { status: "IN_PROGRESS" }
                    });
                    await refreshAll();
                    Ebrms.toast("Task started.");
                } catch (error) {
                    Ebrms.toast(error.message, "error");
                }
                return;
            }
            const resolve = event.target.closest("[data-resolve-task]");
            if (resolve) {
                const task = state.tasks.find(function (item) { return String(item.id) === String(resolve.dataset.resolveTask); });
                if (task) {
                    resolveTask(task);
                }
            }
        });

        try {
            await refreshAll();
        } catch (error) {
            Ebrms.toast(error.message, "error");
        }
    }

    boot();
})();
