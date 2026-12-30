/* Campus Crunch menu page
   Loads /api/menu, renders the product cards, handles category tabs and live
   search, and triggers the shared product-options modal. */

(function () {
    "use strict";

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    const state = {
        data: null,
        items: new Map(),
        activeCategory: "popular",
        search: "",
        observer: null
    };

    const escapeHtml = (value) => String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");

    const icon = (name) => `<svg aria-hidden="true"><use href="#i-${name}"></use></svg>`;
    const delay = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms));

    function productCardMarkup(item, index) {
        const badge = item.badge
            ? `<span class="product-badge ${item.badge === "Deal" ? "badge-deal" : "badge-bestseller"}">
                   ${item.badge === "Deal" ? icon("spark") : icon("flame")}
                   ${escapeHtml(item.badge)}
               </span>`
            : "";

        const oldPrice = item.old_price
            ? `<del>${escapeHtml(item.old_price_display || "")}</del>`
            : "";

        return `
            <article class="product-card" data-product-id="${item.id}"
                     data-search="${escapeHtml(`${item.name} ${item.category} ${item.description}`.toLowerCase())}"
                     style="--delay: ${(index % 8) * 45}ms;">
                <div class="product-media">
                    ${item.image ? `<img src="${escapeHtml(item.image)}" alt="${escapeHtml(item.name)}" loading="lazy">` : ""}
                    <span class="image-fallback">${escapeHtml(item.emoji || "🍽️")}</span>
                    ${badge}
                    <span class="product-media-glow" aria-hidden="true"></span>
                </div>
                <div class="product-body">
                    <div class="product-copy">
                        <h3>${escapeHtml(item.name)}</h3>
                        <p>${escapeHtml(item.description)}</p>
                    </div>
                    <div class="product-bottom">
                        <div class="product-price">
                            <span class="from-label">from</span>
                            <strong>${escapeHtml(item.price_display)}</strong>
                            ${oldPrice}
                        </div>
                        <button type="button" class="add-btn" data-product-id="${item.id}"
                                aria-label="Customise ${escapeHtml(item.name)}" aria-pressed="false">
                            ${icon("plus")}
                            ${icon("check")}
                        </button>
                    </div>
                </div>
            </article>
        `;
    }

    function sectionMarkup(section) {
        return `
            <section class="menu-section" id="section-${section.id}" data-section="${section.id}">
                <div class="menu-section-heading">
                    <div>
                        <h2>${escapeHtml(section.name)}</h2>
                        <p>${escapeHtml(section.subtitle)}</p>
                    </div>
                    <span class="section-count">${section.items.length} item${section.items.length === 1 ? "" : "s"}</span>
                </div>
                <div class="product-grid">
                    ${section.items.map(productCardMarkup).join("")}
                </div>
            </section>
        `;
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

    function revealCards() {
        const cards = $$(".product-card");
        if (reduceMotion || !("IntersectionObserver" in window)) {
            cards.forEach((card) => card.classList.add("is-visible"));
            return;
        }

        if (state.observer) state.observer.disconnect();
        state.observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    const card = entry.target;
                    card.style.transitionDelay = card.style.getPropertyValue("--delay") || "0ms";
                    card.classList.add("is-visible");
                    window.setTimeout(() => {
                        card.style.transitionDelay = "0ms";
                    }, 900);
                    state.observer.unobserve(card);
                }
            });
        }, { threshold: 0.08, rootMargin: "0px 0px -30px 0px" });

        cards.forEach((card) => state.observer.observe(card));
    }

    async function loadMenu() {
        const skeleton = $("#menuSkeleton");
        const sectionsRoot = $("#menuSections");
        const errorState = $("#menuError");

        if (skeleton) skeleton.hidden = false;
        if (sectionsRoot) sectionsRoot.hidden = true;
        if (errorState) errorState.hidden = true;
        $("#menuEmpty").hidden = true;

        try {
            const [data] = await Promise.all([
                fetch("/api/menu", { headers: { Accept: "application/json" } })
                    .then((response) => {
                        if (!response.ok) throw new Error("Menu request failed");
                        return response.json();
                    }),
                delay(360)
            ]);

            state.data = data;
            state.items = new Map(data.sections.flatMap((section) => section.items)
                .map((item) => [item.id, item]));

            sectionsRoot.innerHTML = data.sections.map(sectionMarkup).join("");
            skeleton.hidden = true;
            sectionsRoot.hidden = false;
            bindImageFallbacks(sectionsRoot);
            revealCards();

            if (window.CampusCrunch) {
                window.CampusCrunch.syncProductButtonsFromCart();
            }
            if (state.search) filterMenu();
            requestAnimationFrame(positionIndicator);
        } catch (error) {
            console.error(error);
            skeleton.hidden = true;
            if (errorState) errorState.hidden = false;
        }
    }

    function positionIndicator() {
        const tabs = $("#categoryTabs");
        const indicator = $("#tabIndicator");
        const active = $(".category-tab.is-active", tabs || document);
        if (!tabs || !indicator || !active) return;
        indicator.style.width = `${active.offsetWidth}px`;
        indicator.style.transform = `translateX(${active.offsetLeft}px)`;
        indicator.classList.add("is-ready");
    }

    function setActiveCategory(category, options = {}) {
        state.activeCategory = category;
        $$(".category-tab").forEach((tab) => {
            const active = tab.dataset.category === category;
            tab.classList.toggle("is-active", active);
            tab.setAttribute("aria-selected", active ? "true" : "false");
        });
        positionIndicator();
        activeTabScrollIntoView();

        if (options.scroll === false) return;
        const section = $(`#section-${category}`);
        if (section) {
            section.scrollIntoView({
                behavior: reduceMotion ? "auto" : "smooth",
                block: "start"
            });
        }
    }

    function activeTabScrollIntoView() {
        const tab = $(".category-tab.is-active");
        if (!tab) return;
        const tabs = $("#categoryTabs");
        if (!tabs) return;
        const tabLeft = tab.offsetLeft;
        const tabRight = tabLeft + tab.offsetWidth;
        const visibleLeft = tabs.scrollLeft;
        const visibleRight = visibleLeft + tabs.clientWidth;
        if (tabLeft < visibleLeft || tabRight > visibleRight) {
            tabs.scrollTo({
                left: tabLeft - 24,
                behavior: reduceMotion ? "auto" : "smooth"
            });
        }
    }

    function initTabs() {
        $$(".category-tab").forEach((tab) => {
            tab.addEventListener("click", () => {
                if (state.search) {
                    clearSearch();
                }
                setActiveCategory(tab.dataset.category);
            });
        });
    }

    function initSearch() {
        const search = $("#menuSearch");
        if (!search) return;

        search.addEventListener("input", () => {
            state.search = search.value.trim().toLowerCase();
            filterMenu();
        });

        document.addEventListener("keydown", (event) => {
            const tag = document.activeElement?.tagName;
            if (event.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA") {
                event.preventDefault();
                search.focus();
            }
        });

        $("#clearSearch")?.addEventListener("click", clearSearch);
    }

    function filterMenu() {
        const search = state.search;
        let visibleCards = 0;

        $$(".menu-section").forEach((section) => {
            let sectionHasVisible = false;
            $$(".product-card", section).forEach((card) => {
                const match = !search || card.dataset.search.includes(search);
                card.hidden = !match;
                if (match) {
                    sectionHasVisible = true;
                    visibleCards += 1;
                    card.classList.add("is-visible");
                }
            });
            section.hidden = !sectionHasVisible;
        });

        $("#menuEmpty").hidden = visibleCards !== 0;
        $("#menuSections").hidden = false;

        if (!search) {
            $("#menuEmpty").hidden = true;
        }
    }

    function clearSearch() {
        const search = $("#menuSearch");
        if (!search) return;
        search.value = "";
        state.search = "";
        filterMenu();
        search.focus();
    }

    function initCardClicks() {
        $("#menuSections")?.addEventListener("click", (event) => {
            const card = event.target.closest(".product-card");
            if (!card) return;
            const item = state.items.get(Number(card.dataset.productId));
            if (!item) return;
            window.CampusCrunch?.openProductModal(item, $(".add-btn", card));
        });
    }

    function initMenu() {
        initTabs();
        initSearch();
        initCardClicks();
        $("#retryMenu")?.addEventListener("click", loadMenu);

        window.addEventListener("resize", positionIndicator, { passive: true });
        window.addEventListener("cart:updated", (event) => {
            window.CampusCrunch?.syncProductButtons(event.detail.item_ids);
        });

        document.fonts?.ready.then(positionIndicator);
        loadMenu();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initMenu);
    } else {
        initMenu();
    }
})();
