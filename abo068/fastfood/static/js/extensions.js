/* Campus Crunch account/admin extensions.
   Reorder buttons, AJAX availability switches, delete confirmation dialog,
   account-menu behaviour and dashboard count-up numbers. */

(function () {
    "use strict";

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    function toast(message, type = "success") {
        if (window.CampusCrunch) {
            window.CampusCrunch.toast(message, type);
        } else {
            console.log(`[${type}] ${message}`);
        }
    }

    function initAccountMenus() {
        $$("details.account-menu").forEach((details) => {
            document.addEventListener("click", (event) => {
                if (!details.contains(event.target)) details.removeAttribute("open");
            });
            details.addEventListener("keydown", (event) => {
                if (event.key === "Escape") {
                    details.removeAttribute("open");
                    $("summary", details)?.focus();
                }
            });
        });
    }

    function initReorder() {
        $$("[data-reorder]").forEach((button) => {
            button.addEventListener("click", async () => {
                if (button.disabled) return;
                button.disabled = true;
                const original = button.textContent;
                button.textContent = "Adding…";
                try {
                    const response = await fetch(`/api/orders/${button.dataset.reorder}/reorder`, {
                        method: "POST",
                        headers: { Accept: "application/json" }
                    });
                    const data = await response.json().catch(() => ({}));
                    if (!response.ok) {
                        throw new Error(data.error || "Could not reorder those items.");
                    }

                    toast(data.message || "Order added to your cart.", "success");
                    if (Array.isArray(data.skipped) && data.skipped.length) {
                        toast(`Skipped unavailable items: ${data.skipped.join(", ")}`, "error");
                    }

                    if (window.CampusCrunch) {
                        await window.CampusCrunch.refreshCart();
                        const trigger = $("#cartTrigger");
                        if (trigger && trigger.getAttribute("aria-expanded") !== "true") {
                            trigger.click();
                        }
                    } else {
                        window.location.href = "/menu?cart=open";
                    }
                } catch (error) {
                    toast(error.message, "error");
                } finally {
                    button.disabled = false;
                    button.textContent = original;
                }
            });
        });
    }

    function initAvailabilityToggles() {
        $$("[data-admin-toggle]").forEach((button) => {
            button.addEventListener("click", async () => {
                if (button.disabled) return;
                button.disabled = true;
                const itemId = button.dataset.adminToggle;
                const currentlyAvailable = button.dataset.available === "true";
                try {
                    const response = await fetch(`/admin/menu/${itemId}/toggle`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            Accept: "application/json"
                        },
                        body: JSON.stringify({ available: !currentlyAvailable })
                    });
                    const data = await response.json().catch(() => ({}));
                    if (!response.ok) throw new Error(data.error || "Could not update availability.");

                    button.dataset.available = String(data.available);
                    button.classList.toggle("is-on", data.available);
                    button.classList.toggle("is-off", !data.available);
                    button.setAttribute("aria-pressed", data.available ? "true" : "false");
                    button.innerHTML = `<span class="toggle-dot"></span>${data.available ? "Available" : "Unavailable"}`;
                    button.closest("tr")?.classList.toggle("is-unavailable", !data.available);
                    toast(data.message || "Availability updated.", "success");
                } catch (error) {
                    toast(error.message, "error");
                } finally {
                    button.disabled = false;
                }
            });
        });
    }

    function initDeleteDialog() {
        const dialog = $("#deleteItemDialog");
        if (!dialog) return;
        const form = $("#deleteItemForm");
        const nameNode = $("#deleteItemName");

        const close = () => {
            if (typeof dialog.close === "function") dialog.close();
            else dialog.removeAttribute("open");
        };

        $$("[data-delete-item]").forEach((button) => {
            button.addEventListener("click", () => {
                if (nameNode) nameNode.textContent = button.dataset.name || "this item";
                if (form) form.action = button.dataset.deleteUrl;
                if (typeof dialog.showModal === "function") dialog.showModal();
                else dialog.setAttribute("open", "");
            });
        });

        $$("[data-delete-cancel]", dialog).forEach((button) => {
            button.addEventListener("click", close);
        });
        dialog.addEventListener("click", (event) => {
            if (event.target === dialog) close();
        });
    }

    function initCountUp() {
        const numbers = $$("[data-count-up]");
        if (!numbers.length) return;

        numbers.forEach((element) => {
            const target = Number(element.dataset.value || 0);
            const prefix = element.dataset.prefix || "";
            if (reduceMotion) {
                element.textContent = `${prefix}${target.toLocaleString("en-US")}`;
                return;
            }

            const started = performance.now();
            const duration = 850;
            const tick = (now) => {
                const progress = Math.min((now - started) / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                const value = Math.round(target * eased);
                element.textContent = `${prefix}${value.toLocaleString("en-US")}`;
                if (progress < 1) requestAnimationFrame(tick);
            };
            requestAnimationFrame(tick);
        });
    }

    function init() {
        initAccountMenus();
        initReorder();
        initAvailabilityToggles();
        initDeleteDialog();
        initCountUp();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
