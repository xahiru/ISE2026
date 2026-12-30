(function () {
    "use strict";

    const API_BASE = "/api";
    const TOKEN_KEY = "ebrms_token";
    const USER_KEY = "ebrms_user";

    function token() {
        return sessionStorage.getItem(TOKEN_KEY);
    }

    function currentUser() {
        try {
            return JSON.parse(sessionStorage.getItem(USER_KEY) || "null");
        } catch (error) {
            return null;
        }
    }

    function saveAuth(auth) {
        sessionStorage.setItem(TOKEN_KEY, auth.token);
        sessionStorage.setItem(USER_KEY, JSON.stringify(auth.user));
    }

    function saveUser(user) {
        sessionStorage.setItem(USER_KEY, JSON.stringify(user));
    }

    function clearAuth() {
        sessionStorage.removeItem(TOKEN_KEY);
        sessionStorage.removeItem(USER_KEY);
    }

    function redirectByRole(role) {
        if (role === "ADMIN") {
            window.location.href = "/admin.html";
        } else if (role === "MAINTENANCE_STAFF") {
            window.location.href = "/staff.html";
        } else {
            window.location.href = "/customer.html";
        }
    }

    async function api(path, options) {
        const opts = Object.assign({}, options || {});
        const headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
        const bearer = token();
        if (bearer) {
            headers.Authorization = "Bearer " + bearer;
        }
        if (opts.body && typeof opts.body === "object" && !(opts.body instanceof FormData)) {
            headers["Content-Type"] = "application/json";
            opts.body = JSON.stringify(opts.body);
        }
        opts.headers = headers;

        const response = await fetch(API_BASE + path, opts);
        if (response.status === 401 && path !== "/auth/login") {
            clearAuth();
            window.location.href = "/index.html";
            throw new Error("Your session has expired. Please sign in again.");
        }
        if (response.status === 204) {
            return null;
        }
        let payload = null;
        try {
            payload = await response.json();
        } catch (error) {
            payload = null;
        }
        if (!response.ok) {
            const message = payload && (payload.message || payload.error)
                ? (payload.message || payload.error)
                : "Request failed with status " + response.status;
            throw new Error(message);
        }
        return payload;
    }

    async function guard(expectedRole) {
        if (!token()) {
            window.location.href = "/index.html";
            return null;
        }
        try {
            const user = await api("/auth/me");
            saveUser(user);
            if (expectedRole && user.role !== expectedRole) {
                redirectByRole(user.role);
                return null;
            }
            return user;
        } catch (error) {
            clearAuth();
            window.location.href = "/index.html";
            return null;
        }
    }

    function logout() {
        clearAuth();
        window.location.href = "/index.html";
    }

    function setUserChip(user) {
        const name = document.getElementById("user-name");
        const role = document.getElementById("user-role");
        if (name) {
            name.textContent = user.fullName || user.username;
        }
        if (role) {
            role.textContent = roleLabel(user.role);
        }
    }

    function roleLabel(role) {
        if (role === "MAINTENANCE_STAFF") {
            return "Maintenance Staff";
        }
        if (role === "ADMIN") {
            return "Administrator";
        }
        return "Customer";
    }

    function initNav() {
        const links = Array.from(document.querySelectorAll("[data-view]"));
        if (!links.length) {
            return;
        }
        const defaultLink = links[0];

        function showView(view, updateHash) {
            const target = document.getElementById("view-" + view);
            if (!target) {
                return;
            }
            document.querySelectorAll(".view").forEach(function (section) {
                section.classList.toggle("active", section.id === "view-" + view);
            });
            links.forEach(function (link) {
                link.classList.toggle("active", link.dataset.view === view);
            });
            const active = links.find(function (link) { return link.dataset.view === view; });
            if (active) {
                const title = document.getElementById("page-title");
                const subtitle = document.getElementById("page-subtitle");
                if (title && active.dataset.title) {
                    title.textContent = active.dataset.title;
                }
                if (subtitle && active.dataset.subtitle) {
                    subtitle.textContent = active.dataset.subtitle;
                }
            }
            if (updateHash) {
                history.replaceState(null, "", "#" + view);
            }
        }

        links.forEach(function (link) {
            link.addEventListener("click", function (event) {
                event.preventDefault();
                showView(link.dataset.view, true);
            });
        });

        const initial = (window.location.hash || "").replace("#", "");
        showView(initial && document.getElementById("view-" + initial) ? initial : defaultLink.dataset.view, false);
        window.addEventListener("hashchange", function () {
            const view = (window.location.hash || "").replace("#", "");
            if (view) {
                showView(view, false);
            }
        });

        document.querySelectorAll("[data-logout]").forEach(function (button) {
            button.addEventListener("click", logout);
        });
    }

    function toast(message, type) {
        const container = document.getElementById("toast-container");
        if (!container) {
            return;
        }
        const item = document.createElement("div");
        item.className = "toast" + (type ? " " + type : "");
        item.textContent = message;
        container.appendChild(item);
        window.setTimeout(function () {
            item.remove();
        }, 4200);
    }

    function closeModal() {
        const existing = document.getElementById("app-modal");
        if (existing) {
            existing.remove();
        }
    }

    function openModal(config) {
        closeModal();
        const overlay = document.createElement("div");
        overlay.className = "modal-overlay";
        overlay.id = "app-modal";

        const modal = document.createElement("div");
        modal.className = "modal";

        const title = document.createElement("h3");
        title.textContent = config.title || "";

        const body = document.createElement("div");
        body.className = "modal-body";
        if (config.body instanceof Node) {
            body.appendChild(config.body);
        } else {
            body.innerHTML = config.body || "";
        }

        const actions = document.createElement("div");
        actions.className = "modal-actions";

        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "btn secondary";
        cancel.textContent = config.cancelLabel || "Cancel";
        cancel.addEventListener("click", function () {
            if (config.onCancel) {
                config.onCancel();
            }
            closeModal();
        });

        const confirm = document.createElement("button");
        confirm.type = "button";
        confirm.className = "btn";
        confirm.textContent = config.confirmLabel || "Confirm";
        confirm.addEventListener("click", async function () {
            if (!config.onConfirm) {
                closeModal();
                return;
            }
            confirm.disabled = true;
            try {
                const result = await config.onConfirm();
                if (result !== false) {
                    closeModal();
                }
            } catch (error) {
                toast(error.message, "error");
            } finally {
                confirm.disabled = false;
            }
        });

        actions.appendChild(cancel);
        actions.appendChild(confirm);
        modal.appendChild(title);
        modal.appendChild(body);
        modal.appendChild(actions);
        overlay.appendChild(modal);
        document.getElementById("modal-root").appendChild(overlay);
        return overlay;
    }

    function money(value) {
        return Number(value || 0).toFixed(2) + " RMB";
    }

    function date(value) {
        if (!value) {
            return "—";
        }
        return new Date(value).toLocaleString();
    }

    function esc(value) {
        return String(value == null ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function statusBadge(status) {
        const value = String(status || "");
        let cls = "";
        if (["RENTED", "IN_PROGRESS", "OPEN"].includes(value)) {
            cls = "info";
        } else if (["MAINTENANCE", "UNSUPPORTED"].includes(value)) {
            cls = "warn";
        } else if (["UNAVAILABLE", "DISABLED", "FAILED"].includes(value)) {
            cls = "danger";
        } else if (["COMPLETED", "INACTIVE", "CANCELLED"].includes(value)) {
            cls = "neutral";
        }
        return '<span class="badge ' + cls + '">' + esc(value) + "</span>";
    }

    function fillSelect(select, items, valueKey, labelFn, placeholder) {
        if (!select) {
            return;
        }
        select.innerHTML = "";
        const first = document.createElement("option");
        first.value = "";
        first.textContent = placeholder || "All";
        select.appendChild(first);
        items.forEach(function (item) {
            const option = document.createElement("option");
            option.value = item[valueKey];
            option.textContent = labelFn(item);
            select.appendChild(option);
        });
    }

    function qrGrid(seed) {
        const grid = document.createElement("div");
        grid.className = "qr-grid";
        let value = 0;
        String(seed || "EBRMS").split("").forEach(function (char) {
            value = ((value * 31) + char.charCodeAt(0)) >>> 0;
        });
        for (let i = 0; i < 441; i += 1) {
            value = ((value * 1103515245) + 12345) & 0x7fffffff;
            const cell = document.createElement("span");
            cell.className = "qr-cell" + (((value >> 8) % 2 === 0) ? " dark" : "");
            grid.appendChild(cell);
        }
        return grid;
    }

    async function initProfile(user) {
        const username = document.getElementById("profile-username");
        const fullName = document.getElementById("profile-full-name");
        const phone = document.getElementById("profile-phone");
        const email = document.getElementById("profile-email");
        if (username) {
            username.value = user.username;
        }
        if (fullName) {
            fullName.value = user.fullName || "";
        }
        if (phone) {
            phone.value = user.phone || "";
        }
        if (email) {
            email.value = user.email || "";
        }

        const profileForm = document.getElementById("profile-form");
        if (profileForm) {
            profileForm.addEventListener("submit", async function (event) {
                event.preventDefault();
                try {
                    const updated = await api("/auth/me", {
                        method: "PUT",
                        body: {
                            fullName: fullName.value.trim(),
                            phone: phone.value.trim(),
                            email: email.value.trim()
                        }
                    });
                    saveUser(updated);
                    setUserChip(updated);
                    toast("Profile updated.");
                } catch (error) {
                    toast(error.message, "error");
                }
            });
        }

        const passwordForm = document.getElementById("password-form");
        if (passwordForm) {
            passwordForm.addEventListener("submit", async function (event) {
                event.preventDefault();
                const current = document.getElementById("current-password");
                const next = document.getElementById("new-password");
                try {
                    await api("/auth/me/password", {
                        method: "PUT",
                        body: {
                            currentPassword: current.value,
                            newPassword: next.value
                        }
                    });
                    passwordForm.reset();
                    toast("Password changed.");
                } catch (error) {
                    toast(error.message, "error");
                }
            });
        }
    }

    window.Ebrms = {
        api: api,
        guard: guard,
        logout: logout,
        setUserChip: setUserChip,
        initNav: initNav,
        initProfile: initProfile,
        toast: toast,
        openModal: openModal,
        closeModal: closeModal,
        money: money,
        date: date,
        esc: esc,
        statusBadge: statusBadge,
        fillSelect: fillSelect,
        qrGrid: qrGrid,
        saveAuth: saveAuth,
        saveUser: saveUser,
        currentUser: currentUser,
        redirectByRole: redirectByRole,
        roleLabel: roleLabel
    };
})();
