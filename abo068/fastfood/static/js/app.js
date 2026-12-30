/* Campus Crunch shared front-end
   ---------------------------------------------------------------
   This file owns:
   - the sticky header state
   - toast notifications
   - the slide-in cart drawer and /api/cart requests
   - the product options modal
   - checkout order-type syncing
   - ripple, flying-dot and badge animations
   --------------------------------------------------------------- */

(function () {
    "use strict";

    const cfg = window.APP_CONFIG || {};
    const body = document.body;
    const page = body.dataset.page || "page";
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    const state = {
        cart: null,
        modalItem: null,
        modalTrigger: null,
        modalQty: 1,
        drawerOpen: false,
        drawerTrigger: null,
        backdropTimer: null,
        cartDirty: false,
        lastCount: Number($("#cartCount")?.textContent || 0)
    };

    const money = (value) => {
        const amount = Math.round(Number(value) || 0);
        return `${cfg.currency || "CNY"} ${amount.toLocaleString("en-US")}`;
    };

    const escapeHtml = (value) => String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");

    const icon = (name) => `<svg aria-hidden="true"><use href="#i-${name}"></use></svg>`;

    /* --------------------------- Toasts ------------------------------- */

    function toast(message, type = "success") {
        const root = $("#toastRoot");
        if (!root) return;

        while (root.children.length >= 3) {
            root.firstElementChild.remove();
        }

        const element = document.createElement("div");
        element.className = `toast toast-${type}`;
        element.innerHTML = `
            <span class="toast-icon">${type === "error" ? "!" : type === "info" ? icon("spark") : icon("check")}</span>
            <span class="toast-message">${escapeHtml(message)}</span>
            <button type="button" class="toast-close" aria-label="Dismiss notification">×</button>
        `;
        root.appendChild(element);

        const dismiss = () => {
            element.classList.remove("is-visible");
            window.setTimeout(() => element.remove(), 220);
        };

        $(".toast-close", element).addEventListener("click", dismiss);
        requestAnimationFrame(() => element.classList.add("is-visible"));
        window.setTimeout(dismiss, type === "error" ? 4600 : 3400);
    }

    function initFlashToasts() {
        const stack = $("#serverFlashes");
        if (!stack) return;
        $$(".flash-item", stack).forEach((item, index) => {
            window.setTimeout(() => {
                toast(item.textContent.trim(), item.dataset.category === "error" ? "error" : "success");
            }, index * 90);
        });
        stack.remove();
    }

    /* ---------------------------- API --------------------------------- */

    async function api(url, options = {}) {
        const requestOptions = {
            ...options,
            headers: {
                Accept: "application/json",
                ...(options.body ? { "Content-Type": "application/json" } : {}),
                ...(options.headers || {})
            }
        };
        const response = await fetch(url, requestOptions);
        let data = {};
        try {
            data = await response.json();
        } catch (_error) {
            data = {};
        }
        if (!response.ok) {
            throw new Error(data.error || "Something went wrong. Please try again.");
        }
        return data;
    }

    /* -------------------------- Header -------------------------------- */

    function initHeader() {
        const header = $("#siteHeader");
        if (!header) return;
        const update = () => header.classList.toggle("is-scrolled", window.scrollY > 12);
        update();
        window.addEventListener("scroll", update, { passive: true });
    }

    function initAddressPicker() {
        const picker = $("#addressPicker");
        const button = $("#addressButton");
        const menu = $("#addressMenu");
        const label = $("#addressLabel");
        if (!picker || !button || !menu || !label) return;

        const savedAddress = (() => {
            try {
                return window.localStorage.getItem("campus-crunch-address");
            } catch (_error) {
                return null;
            }
        })();
        if (savedAddress) {
            label.textContent = savedAddress;
            $$("[data-address]", menu).forEach((option) => {
                const selected = option.dataset.address === savedAddress;
                option.classList.toggle("is-selected", selected);
                option.setAttribute("aria-selected", selected ? "true" : "false");
            });
        }

        const close = () => {
            menu.hidden = true;
            button.setAttribute("aria-expanded", "false");
        };
        const open = () => {
            menu.hidden = false;
            button.setAttribute("aria-expanded", "true");
        };

        button.addEventListener("click", () => {
            if (menu.hidden) open();
            else close();
        });

        $$("[data-address]", menu).forEach((option) => {
            option.addEventListener("click", () => {
                label.textContent = option.dataset.address;
                try {
                    window.localStorage.setItem("campus-crunch-address", option.dataset.address);
                } catch (_error) {
                    // Private browsing can disable localStorage; the demo still works.
                }
                $$("[data-address]", menu).forEach((candidate) => {
                    const selected = candidate === option;
                    candidate.classList.toggle("is-selected", selected);
                    candidate.setAttribute("aria-selected", selected ? "true" : "false");
                });
                close();
                toast(`Delivering to ${option.dataset.address}.`, "info");
            });
        });

        document.addEventListener("click", (event) => {
            if (!picker.contains(event.target)) close();
        });
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !menu.hidden) {
                close();
                button.focus();
            }
        });
    }

    /* -------------------------- Ripple -------------------------------- */

    function initRipple() {
        document.addEventListener("click", (event) => {
            const toastTrigger = event.target.closest("[data-toast]");
            if (toastTrigger) {
                event.preventDefault();
                toast(toastTrigger.dataset.toast, "info");
            }

            const button = event.target.closest("[data-ripple]");
            if (!button || reduceMotion) return;
            const rect = button.getBoundingClientRect();
            const ripple = document.createElement("span");
            const size = Math.max(rect.width, rect.height) * 1.4;
            ripple.className = "ripple";
            ripple.style.width = `${size}px`;
            ripple.style.height = `${size}px`;
            ripple.style.left = `${event.clientX - rect.left - size / 2}px`;
            ripple.style.top = `${event.clientY - rect.top - size / 2}px`;
            button.appendChild(ripple);
            window.setTimeout(() => ripple.remove(), 650);
        });
    }

    /* ----------------------- Cart rendering --------------------------- */

    function updateBadge(count) {
        const badge = $("#cartCount");
        const trigger = $("#cartTrigger");
        if (!badge) return;
        const oldCount = state.lastCount;
        badge.textContent = String(count);
        badge.hidden = count === 0;
        state.lastCount = count;
        if (count !== oldCount && trigger) {
            trigger.classList.remove("is-bouncing");
            void trigger.offsetWidth;
            trigger.classList.add("is-bouncing");
            window.setTimeout(() => trigger.classList.remove("is-bouncing"), 520);
        }
    }

    function animateMoney(element, value, animate = true) {
        if (!element) return;
        const target = Number(value) || 0;
        const start = Number(element.dataset.value || 0);
        element.dataset.value = String(target);
        if (!animate || reduceMotion || start === target) {
            element.textContent = money(target);
            return;
        }
        const started = performance.now();
        const duration = 320;
        const tick = (now) => {
            const progress = Math.min((now - started) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            element.textContent = money(start + (target - start) * eased);
            if (progress < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
    }

    function freeDeliveryMarkup(cart) {
        const subtotal = Number(cart.totals.subtotal) || 0;
        const threshold = Number(cfg.freeDeliveryThreshold) || 60;
        const remaining = Math.max(threshold - subtotal, 0);
        const percent = Math.min(Math.round((subtotal / threshold) * 100), 100);

        if (!cart.items.length) return "";

        if (cart.order_type === "delivery" && subtotal < threshold) {
            return `
                <div class="delivery-progress-card">
                    <div class="delivery-progress-copy">
                        <span>${icon("bike")} Add ${money(remaining)} more for free delivery</span>
                        <strong>${percent}%</strong>
                    </div>
                    <div class="progress-track"><span style="width: ${percent}%"></span></div>
                </div>
            `;
        }

        return `
            <div class="delivery-banner">
                <span class="delivery-banner-icon">${icon("check")}</span>
                <div>
                    <strong>${cart.order_type === "pickup" ? "Pickup selected" : "You've unlocked free delivery"}</strong>
                    <p>${cart.order_type === "pickup" ? "Collect your order at the counter." : "Your delivery fee is on us."}</p>
                </div>
            </div>
        `;
    }

    function cartLineMarkup(line) {
        return `
            <div class="cart-line" data-line-id="${escapeHtml(line.line_id)}">
                <div class="thumb thumb-sm">
                    ${line.image_url ? `<img src="${escapeHtml(line.image_url)}" alt="" loading="lazy">` : ""}
                    <span class="image-fallback">${escapeHtml(line.emoji || "🍽️")}</span>
                </div>
                <div class="cart-line-copy">
                    <div class="cart-line-top">
                        <strong>${escapeHtml(line.name)}</strong>
                        <button type="button" class="line-remove" data-remove-line="${escapeHtml(line.line_id)}"
                                aria-label="Remove ${escapeHtml(line.name)}">${icon("trash")}</button>
                    </div>
                    <span class="cart-line-option">${escapeHtml(line.option_text)}</span>
                    <div class="cart-line-bottom">
                        <div class="quantity-stepper">
                            <button type="button" data-qty-action="minus" data-line-id="${escapeHtml(line.line_id)}"
                                    ${line.quantity <= 1 ? "disabled" : ""} aria-label="Decrease quantity">−</button>
                            <span>${line.quantity}</span>
                            <button type="button" data-qty-action="plus" data-line-id="${escapeHtml(line.line_id)}"
                                    ${line.quantity >= 20 ? "disabled" : ""} aria-label="Increase quantity">+</button>
                        </div>
                        <strong class="cart-line-price">${money(line.line_total)}</strong>
                    </div>
                </div>
            </div>
        `;
    }

    function upsellMarkup(item) {
        return `
            <button type="button" class="upsell-card" data-upsell-id="${item.id}">
                <span class="thumb thumb-xs">
                    ${item.image ? `<img src="${escapeHtml(item.image)}" alt="" loading="lazy">` : ""}
                    <span class="image-fallback">${escapeHtml(item.emoji || "🍽️")}</span>
                </span>
                <span class="upsell-copy">
                    <strong>${escapeHtml(item.name)}</strong>
                    <small>${money(item.price)}</small>
                </span>
                <span class="upsell-plus">+</span>
            </button>
        `;
    }

    function promoMarkup(cart) {
        if (cart.promo) {
            return `
                <div class="promo-applied">
                    <span>${icon("spark")} <strong>${escapeHtml(cart.promo.code)}</strong> applied · ${cart.promo.percent}% off</span>
                    <button type="button" class="text-button" data-remove-promo>Remove</button>
                </div>
            `;
        }
        return `
            <button type="button" class="drawer-row promo-trigger" data-promo-toggle>
                <span class="row-icon">${icon("spark")}</span>
                <span class="row-label">Add promo code</span>
                <span class="row-value">${icon("chevron")}</span>
            </button>
            <form class="promo-form" id="promoForm" hidden>
                <input type="text" id="promoInput" maxlength="20" placeholder="Try SAVE10"
                       autocomplete="off" aria-label="Promo code">
                <button type="submit" class="btn btn-dark btn-sm">Apply</button>
            </form>
        `;
    }

    function renderCart(options = {}) {
        const cart = state.cart;
        const drawer = $("#cartDrawer");
        if (!cart || !drawer) return;

        const animate = options.animate !== false;
        $("#drawerCount").textContent = `${cart.count} item${cart.count === 1 ? "" : "s"}`;
        $("#freeDeliveryPanel").innerHTML = freeDeliveryMarkup(cart);

        const itemsRoot = $("#drawerItems");
        if (!cart.items.length) {
            itemsRoot.innerHTML = `
                <div class="drawer-empty">
                    <div class="state-icon">${icon("bag")}</div>
                    <h3>Your cart is empty</h3>
                    <p>Add something tasty from the menu.</p>
                    <a href="/menu" class="btn btn-primary btn-sm">Browse menu</a>
                </div>
            `;
        } else {
            itemsRoot.innerHTML = cart.items.map(cartLineMarkup).join("");
        }

        $("#upsellList").innerHTML = (cart.upsells || []).map(upsellMarkup).join("");
        $("#upsellSection").hidden = !(cart.upsells || []).length;

        $("#notePreview").textContent = cart.kitchen_note
            ? (cart.kitchen_note.length > 26
                ? `${cart.kitchen_note.slice(0, 26)}…`
                : cart.kitchen_note)
            : "Add";
        $("#notePreview").classList.toggle("has-note", Boolean(cart.kitchen_note));
        const noteInput = $("#kitchenNote");
        if (noteInput && document.activeElement !== noteInput) {
            noteInput.value = cart.kitchen_note || "";
        }
        updateNoteCount();

        $("#cutleryToggle").checked = Boolean(cart.cutlery);
        $("#promoArea").innerHTML = promoMarkup(cart);

        const t = cart.totals;
        animateMoney($("[data-cart-subtotal]"), t.subtotal, animate);
        animateMoney($("[data-cart-discount]"), t.discount, animate);
        animateMoney($("[data-cart-tax]"), t.tax, animate);
        animateMoney($("[data-cart-total]"), t.total, animate);
        $("#discountRow").hidden = t.discount <= 0;

        const delivery = $("#deliveryValue");
        if (t.delivery_fee === 0) {
            delivery.innerHTML = `
                <span class="strike">${money(cfg.deliveryFee || 0)}</span>
                <span class="free-text">Free</span>
            `;
        } else {
            delivery.textContent = money(t.delivery_fee);
        }

        const checkout = $("#drawerCheckout");
        if (cart.items.length === 0) {
            if (checkout.getAttribute("href")) {
                checkout.dataset.href = checkout.getAttribute("href");
            }
            checkout.removeAttribute("href");
            checkout.setAttribute("tabindex", "-1");
        } else {
            checkout.setAttribute("href", checkout.dataset.href || "/checkout");
            checkout.removeAttribute("tabindex");
        }
        checkout.classList.toggle("is-disabled", cart.items.length === 0);
        checkout.setAttribute("aria-disabled", cart.items.length === 0 ? "true" : "false");

        bindImageFallbacks(drawer);

        if (options.popBanner && cart.items.length) {
            const panel = $("#freeDeliveryPanel");
            panel.classList.add("just-unlocked");
            window.setTimeout(() => panel.classList.remove("just-unlocked"), 700);
        }
    }

    function bindImageFallbacks(root) {
        $$("img", root).forEach((img) => {
            const fallback = () => {
                img.style.display = "none";
                if (img.parentElement) img.parentElement.classList.add("img-fallback");
            };
            img.addEventListener("error", fallback, { once: true });
            if (img.complete && img.naturalWidth === 0) fallback();
        });
    }

    function syncProductButtons(itemIds = []) {
        const ids = new Set((itemIds || []).map(Number));
        $$(".add-btn[data-product-id]").forEach((button) => {
            const added = ids.has(Number(button.dataset.productId));
            button.classList.toggle("is-added", added);
            button.setAttribute("aria-pressed", added ? "true" : "false");
        });
    }

    function updateCheckoutSummary(cart) {
        if (page !== "checkout") return;
        const t = cart.totals;
        const setText = (selector, value) => {
            const element = $(selector);
            if (element) element.textContent = value;
        };
        setText("[data-checkout-subtotal]", money(t.subtotal));
        setText("[data-checkout-tax]", money(t.tax));
        setText("[data-checkout-total]", money(t.total));
        setText("[data-pay-total]", money(t.total));

        const delivery = $("[data-checkout-delivery]");
        if (delivery) {
            delivery.innerHTML = t.delivery_fee === 0
                ? '<span class="free-text">Free</span>'
                : escapeHtml(money(t.delivery_fee));
        }

        const discountRow = $("#checkoutDiscountRow");
        if (discountRow) {
            discountRow.hidden = t.discount <= 0;
            const discount = $("[data-checkout-discount]");
            if (discount) discount.textContent = `−${money(t.discount)}`;
        }

        const orderTypeLabel = $("[data-summary-order-type]");
        if (orderTypeLabel) {
            orderTypeLabel.textContent = t.order_type.charAt(0).toUpperCase() + t.order_type.slice(1);
        }

        const notice = $("#checkoutDeliveryNotice");
        if (notice) {
            notice.hidden = !t.free_delivery;
            if (t.free_delivery) {
                notice.innerHTML = `${icon("check")}${t.order_type === "pickup"
                    ? "Pickup selected — no delivery fee"
                    : "You've unlocked free delivery"}`;
            }
        }
    }

    function applyCart(payload, options = {}) {
        const previousSubtotal = state.cart?.totals?.subtotal ?? 0;
        state.cart = payload;
        updateBadge(payload.count);
        renderCart({
            animate: options.animate !== false,
            popBanner: previousSubtotal < cfg.freeDeliveryThreshold
                && payload.totals.subtotal >= cfg.freeDeliveryThreshold
        });
        syncProductButtons(payload.item_ids);
        updateCheckoutSummary(payload);
        if (options.dirty) state.cartDirty = true;
        window.dispatchEvent(new CustomEvent("cart:updated", { detail: payload }));
    }

    async function refreshCart() {
        if (!$("#cartDrawer")) return;
        try {
            const payload = await api("/api/cart");
            applyCart(payload, { animate: false });
        } catch (error) {
            console.warn("Cart could not be loaded:", error);
        }
    }

    /* ---------------------------- Drawer ------------------------------ */

    function openDrawer(trigger = null) {
        const drawer = $("#cartDrawer");
        const backdrop = $("#cartBackdrop");
        if (!drawer) return;
        if (!state.cart) refreshCart();

        state.drawerTrigger = trigger || $("#cartTrigger");
        state.drawerOpen = true;

        if (backdrop) backdrop.hidden = false;
        window.clearTimeout(state.backdropTimer);
        document.body.classList.add("drawer-open");
        drawer.removeAttribute("inert");
        drawer.inert = false;
        drawer.setAttribute("aria-hidden", "false");
        $("#cartTrigger")?.setAttribute("aria-expanded", "true");

        requestAnimationFrame(() => {
            drawer.classList.add("is-open");
            backdrop?.classList.add("is-open");
        });

        window.setTimeout(() => {
            if (!state.drawerOpen) return;
            const close = $("[data-cart-close]", drawer);
            if (close) close.focus({ preventScroll: true });
        }, reduceMotion ? 0 : 180);
    }

    function closeDrawer() {
        const drawer = $("#cartDrawer");
        const backdrop = $("#cartBackdrop");
        if (!drawer || !state.drawerOpen) return;

        state.drawerOpen = false;
        drawer.classList.remove("is-open");
        backdrop?.classList.remove("is-open");
        drawer.setAttribute("aria-hidden", "true");
        drawer.setAttribute("inert", "");
        drawer.inert = true;
        $("#cartTrigger")?.setAttribute("aria-expanded", "false");
        document.body.classList.remove("drawer-open");

        window.clearTimeout(state.backdropTimer);
        state.backdropTimer = window.setTimeout(() => {
            if (backdrop) backdrop.hidden = true;
        }, reduceMotion ? 0 : 280);

        const focusTarget = state.drawerTrigger || $("#cartTrigger");
        focusTarget?.focus({ preventScroll: true });

        if (page === "checkout" && state.cartDirty) {
            window.setTimeout(() => window.location.reload(), 220);
        }
    }

    async function updateQuantity(lineId, nextQuantity) {
        if (nextQuantity < 1 || nextQuantity > 20) return;
        try {
            const payload = await api("/api/cart/update", {
                method: "PATCH",
                body: JSON.stringify({ line_id: lineId, quantity: nextQuantity })
            });
            applyCart(payload, { animate: true, dirty: page === "checkout" });
        } catch (error) {
            toast(error.message, "error");
        }
    }

    async function removeLine(lineId, row) {
        row?.classList.add("is-removing");
        await new Promise((resolve) => window.setTimeout(resolve, reduceMotion ? 0 : 180));
        try {
            const payload = await api("/api/cart/remove", {
                method: "POST",
                body: JSON.stringify({ line_id: lineId })
            });
            applyCart(payload, { animate: true, dirty: page === "checkout" });
            toast("Item removed from your order.", "info");
        } catch (error) {
            row?.classList.remove("is-removing");
            toast(error.message, "error");
        }
    }

    async function savePreferences(data, message = null) {
        try {
            const payload = await api("/api/cart/preferences", {
                method: "POST",
                body: JSON.stringify(data)
            });
            applyCart(payload, { animate: true, dirty: page === "checkout" });
            if (message) toast(message, "success");
        } catch (error) {
            toast(error.message, "error");
        }
    }

    function updateNoteCount() {
        const input = $("#kitchenNote");
        const counter = $("#noteCharCount");
        if (input && counter) counter.textContent = `${input.value.length}/200`;
    }

    function initDrawer() {
        const drawer = $("#cartDrawer");
        if (!drawer) return;

        $("#cartTrigger")?.addEventListener("click", (event) => {
            if (state.drawerOpen) {
                closeDrawer();
            } else {
                openDrawer(event.currentTarget);
            }
        });
        $$("[data-open-cart]").forEach((button) => {
            button.addEventListener("click", () => openDrawer(button));
        });

        drawer.addEventListener("click", async (event) => {
            if (event.target.closest("[data-cart-close]")) {
                closeDrawer();
                return;
            }

            const qtyButton = event.target.closest("[data-qty-action]");
            if (qtyButton) {
                const lineId = qtyButton.dataset.lineId;
                const line = state.cart?.items.find((item) => item.line_id === lineId);
                if (!line) return;
                const quantity = line.quantity + (qtyButton.dataset.qtyAction === "plus" ? 1 : -1);
                updateQuantity(lineId, quantity);
                return;
            }

            const removeButton = event.target.closest("[data-remove-line]");
            if (removeButton) {
                removeLine(removeButton.dataset.removeLine, removeButton.closest(".cart-line"));
                return;
            }

            const upsell = event.target.closest("[data-upsell-id]");
            if (upsell) {
                const item = (state.cart?.upsells || []).find(
                    (candidate) => candidate.id === Number(upsell.dataset.upsellId)
                );
                if (item) {
                    addToCart(item, { size: "Medium", extras: [], quantity: 1 }, upsell, { openAfter: false });
                }
                return;
            }

            const promoTrigger = event.target.closest("[data-promo-toggle]");
            if (promoTrigger) {
                const form = $("#promoForm");
                if (form) {
                    form.hidden = !form.hidden;
                    if (!form.hidden) $("#promoInput")?.focus();
                }
                return;
            }

            const removePromo = event.target.closest("[data-remove-promo]");
            if (removePromo) {
                try {
                    const payload = await api("/api/cart/promo", { method: "DELETE" });
                    applyCart(payload, { animate: true, dirty: page === "checkout" });
                    toast(payload.message || "Promo code removed.", "info");
                } catch (error) {
                    toast(error.message, "error");
                }
            }
        });

        drawer.addEventListener("submit", async (event) => {
            if (event.target.id !== "promoForm") return;
            event.preventDefault();
            const input = $("#promoInput");
            const code = input?.value.trim();
            if (!code) return;
            try {
                const payload = await api("/api/cart/promo", {
                    method: "POST",
                    body: JSON.stringify({ code })
                });
                applyCart(payload, { animate: true, dirty: page === "checkout" });
                toast(payload.message || "Promo applied.", "success");
            } catch (error) {
                toast(error.message, "error");
            }
        });

        $$("[data-cart-close]").forEach((element) => {
            if (element.id === "cartBackdrop") {
                element.addEventListener("click", closeDrawer);
            }
        });

        $("#noteToggle")?.addEventListener("click", () => {
            const editor = $("#noteEditor");
            if (!editor) return;
            editor.hidden = !editor.hidden;
            if (!editor.hidden) {
                $("#kitchenNote").value = state.cart?.kitchen_note || "";
                updateNoteCount();
                $("#kitchenNote").focus();
            }
        });

        $("#kitchenNote")?.addEventListener("input", updateNoteCount);
        $("#kitchenNote")?.addEventListener("keydown", (event) => {
            if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                event.preventDefault();
                $("#saveNote")?.click();
            }
        });

        $("#saveNote")?.addEventListener("click", async () => {
            const note = $("#kitchenNote").value.trim();
            await savePreferences({ kitchen_note: note }, "Kitchen note saved.");
            $("#noteEditor").hidden = true;
        });

        $("#cutleryToggle")?.addEventListener("change", (event) => {
            savePreferences({ cutlery: event.currentTarget.checked });
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && state.drawerOpen) closeDrawer();
        });
    }

    function flyToCart(origin) {
        const target = $("#cartTrigger");
        if (!origin || !target || reduceMotion) return;
        const from = origin.getBoundingClientRect();
        const to = target.getBoundingClientRect();
        const dot = document.createElement("span");
        dot.className = "fly-dot";
        dot.style.left = `${from.left + from.width / 2}px`;
        dot.style.top = `${from.top + from.height / 2}px`;
        document.body.appendChild(dot);

        const dx = (to.left + to.width / 2) - (from.left + from.width / 2);
        const dy = (to.top + to.height / 2) - (from.top + from.height / 2);
        dot.animate(
            [
                { transform: "translate(0, 0) scale(1)", opacity: 1 },
                { transform: `translate(${dx * 0.55}px, ${dy * 0.55 - 42}px) scale(1.15)`, opacity: 1, offset: 0.5 },
                { transform: `translate(${dx}px, ${dy}px) scale(0.4)`, opacity: 0.2 }
            ],
            { duration: 620, easing: "cubic-bezier(.2,.8,.3,1)" }
        ).onfinish = () => dot.remove();
    }

    /* --------------------------- Product modal ------------------------ */

    function openProductModal(item, trigger = null) {
        const dialog = $("#productModal");
        if (!dialog || !item) return;

        state.modalItem = item;
        state.modalTrigger = trigger;
        state.modalQty = 1;
        state.lastError = null;
        $("#modalError").hidden = true;
        $("#modalError").textContent = "";

        $("#modalTitle").textContent = item.name;
        $("#modalCategory").textContent = item.category;
        $("#modalDescription").textContent = item.description;
        $("#modalBasePrice").textContent = money(item.price);
        $("#modalQty").textContent = "1";

        const badge = $("#modalBadge");
        badge.hidden = !item.badge;
        badge.textContent = item.badge || "";
        badge.className = `image-badge ${item.badge === "Deal" ? "badge-deal" : "badge-bestseller"}`;

        const image = $("#modalImage");
        const fallback = $("#modalFallback");
        fallback.textContent = item.emoji || "🍽️";
        const media = $(".modal-media");
        media.classList.remove("img-fallback");
        image.style.display = item.image ? "" : "none";
        image.onerror = () => {
            image.style.display = "none";
            media.classList.add("img-fallback");
        };
        if (item.image) {
            image.src = item.image;
        } else {
            image.removeAttribute("src");
            media.classList.add("img-fallback");
        }
        image.alt = item.name;

        $("#modalSizes").innerHTML = item.sizes.map((size, index) => `
            <label class="option-tile">
                <input type="radio" name="modalSize" value="${escapeHtml(size.name)}"
                       data-extra="${size.extra}" ${index === 0 ? "checked" : ""}>
                <span>${escapeHtml(size.name)}</span>
                <small>${size.extra > 0 ? `+ ${money(size.extra)}` : "Included"}</small>
            </label>
        `).join("");

        $("#modalExtras").innerHTML = item.extras.map((extra) => `
            <label class="option-check">
                <input type="checkbox" name="modalExtra" value="${escapeHtml(extra.name)}"
                       data-price="${extra.price}">
                <span>${escapeHtml(extra.name)}</span>
                <small>${extra.price > 0 ? `+ ${money(extra.price)}` : "Free"}</small>
            </label>
        `).join("");

        const extrasSection = $("#modalExtras").closest(".modal-section");
        extrasSection.hidden = !item.extras.length;

        $("#modalSizes").querySelectorAll("input").forEach((input) => {
            input.addEventListener("change", updateModalTotal);
        });
        $("#modalExtras").querySelectorAll("input").forEach((input) => {
            input.addEventListener("change", updateModalTotal);
        });

        updateModalTotal();

        const modalContent = $(".modal-content");
        if (modalContent) modalContent.scrollTop = 0;

        if (!dialog.open) {
            if (typeof dialog.showModal === "function") {
                dialog.showModal();
            } else {
                dialog.setAttribute("open", "");
            }
        }
        document.body.classList.add("modal-open");
    }

    function closeModal() {
        const dialog = $("#productModal");
        if (!dialog) return;
        if (typeof dialog.close === "function") {
            dialog.close();
        } else {
            dialog.removeAttribute("open");
        }
        document.body.classList.remove("modal-open");
        state.modalItem = null;
    }

    function updateModalTotal() {
        const item = state.modalItem;
        if (!item) return;
        const size = $('input[name="modalSize"]:checked');
        const extras = $$('input[name="modalExtra"]:checked');
        const sizeExtra = Number(size?.dataset.extra || 0);
        const extraTotal = extras.reduce((sum, input) => sum + Number(input.dataset.price || 0), 0);
        const unit = Number(item.price) + sizeExtra + extraTotal;
        $("#modalTotal").textContent = money(unit * state.modalQty);
    }

    function initModal() {
        const dialog = $("#productModal");
        if (!dialog) return;

        $$("[data-modal-close]", dialog).forEach((button) => {
            button.addEventListener("click", closeModal);
        });

        dialog.addEventListener("click", (event) => {
            if (event.target === dialog) closeModal();
        });

        dialog.addEventListener("close", () => {
            document.body.classList.remove("modal-open");
            state.modalItem = null;
        });

        $("#modalQtyMinus")?.addEventListener("click", () => {
            state.modalQty = Math.max(1, state.modalQty - 1);
            $("#modalQty").textContent = String(state.modalQty);
            updateModalTotal();
        });

        $("#modalQtyPlus")?.addEventListener("click", () => {
            state.modalQty = Math.min(20, state.modalQty + 1);
            $("#modalQty").textContent = String(state.modalQty);
            updateModalTotal();
        });

        $("#modalAdd")?.addEventListener("click", async () => {
            const item = state.modalItem;
            if (!item) return;
            const button = $("#modalAdd");
            const size = $('input[name="modalSize"]:checked')?.value || "Medium";
            const extras = $$('input[name="modalExtra"]:checked').map((input) => input.value);
            button.disabled = true;
            button.classList.add("is-loading");
            const added = await addToCart(
                item,
                { size, extras, quantity: state.modalQty },
                state.modalTrigger,
                { openAfter: true }
            );
            button.disabled = false;
            button.classList.remove("is-loading");
            if (added) {
                closeModal();
            } else {
                const errorBox = $("#modalError");
                errorBox.textContent = state.lastError || "Could not add this item. Please try again.";
                errorBox.hidden = false;
            }
        });
    }

    async function addToCart(item, options, trigger = null, settings = {}) {
        state.lastError = null;
        try {
            const payload = await api("/api/cart/add", {
                method: "POST",
                body: JSON.stringify({
                    item_id: item.id,
                    quantity: options.quantity || 1,
                    size: options.size || "Medium",
                    extras: options.extras || []
                })
            });
            applyCart(payload, { animate: true, dirty: page === "checkout" });
            if (payload.message) toast(payload.message, "success");
            if (trigger) {
                trigger.classList.add("is-popping");
                window.setTimeout(() => trigger.classList.remove("is-popping"), 500);
                flyToCart(trigger);
            }
            if (settings.openAfter !== false && !state.drawerOpen) {
                window.setTimeout(() => openDrawer(trigger), reduceMotion ? 0 : 300);
            }
            return true;
        } catch (error) {
            state.lastError = error.message;
            toast(error.message, "error");
            return false;
        }
    }

    /* ---------------------- Order type switching ---------------------- */

    function updateOrderTypeLabels(type) {
        const addressLabel = $(".address-pill small");
        const etaLabel = $(".eta-pill small");
        if (addressLabel) addressLabel.textContent = type === "pickup" ? "Pick up from" : "Deliver to";
        if (etaLabel) etaLabel.textContent = type === "pickup" ? "Ready in" : "Delivery in";
    }

    function setOrderType(type, options = {}) {
        if (!["delivery", "pickup"].includes(type)) return;
        body.dataset.orderType = type;
        cfg.orderType = type;

        $$(".order-toggle-btn").forEach((button) => {
            button.classList.toggle("is-active", button.dataset.orderType === type);
            button.setAttribute("aria-pressed", button.dataset.orderType === type ? "true" : "false");
        });
        $$('input[name="order_type"]').forEach((radio) => {
            radio.checked = radio.value === type;
        });
        syncAddressVisibility(type);
        updateOrderTypeLabels(type);

        api("/api/cart/preferences", {
            method: "POST",
            body: JSON.stringify({ order_type: type })
        }).then((payload) => {
            applyCart(payload, { animate: true });
            if (!options.silent) {
                toast(type === "delivery" ? "Delivery selected." : "Pickup selected.", "info");
            }
        }).catch((error) => toast(error.message, "error"));
    }

    function syncAddressVisibility(type) {
        const field = $("#addressField");
        if (!field) return;
        const isPickup = type === "pickup";
        field.classList.toggle("is-hidden", isPickup);
        const textarea = $("#address");
        if (textarea) textarea.required = !isPickup;
    }

    function initOrderType() {
        updateOrderTypeLabels(body.dataset.orderType);
        $$(".order-toggle-btn").forEach((button) => {
            button.addEventListener("click", () => {
                if (button.dataset.orderType === body.dataset.orderType) return;
                setOrderType(button.dataset.orderType);
            });
        });
    }

    function initCheckout() {
        if (page !== "checkout") return;
        syncAddressVisibility(body.dataset.orderType);
        $$('input[name="order_type"]').forEach((radio) => {
            radio.addEventListener("change", () => {
                if (radio.checked) setOrderType(radio.value);
            });
        });
    }

    /* ------------------------- Boot / exports ------------------------- */

    function init() {
        initHeader();
        initAddressPicker();
        initRipple();
        initFlashToasts();
        initDrawer();
        initModal();
        initOrderType();
        initCheckout();

        if ($("#cartDrawer")) {
            refreshCart().then(() => {
                const params = new URLSearchParams(window.location.search);
                if (params.get("cart") === "open") openDrawer();
            });
        }

        bindImageFallbacks(document);
    }

    window.CampusCrunch = {
        openProductModal,
        addToCart,
        money,
        toast,
        syncProductButtons,
        syncProductButtonsFromCart: () => syncProductButtons(state.cart?.item_ids || []),
        getCart: () => state.cart,
        refreshCart
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
