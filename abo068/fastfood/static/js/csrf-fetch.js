/* Add the CSRF token to every fetch() request that changes state.
   Loaded before app.js so the existing cart drawer automatically benefits. */

(function () {
    "use strict";

    const meta = document.querySelector('meta[name="csrf-token"]');
    if (!meta) return;

    const token = meta.getAttribute("content");
    const originalFetch = window.fetch.bind(window);

    window.fetch = function (resource, options = {}) {
        const method = String(
            options.method || (resource instanceof Request ? resource.method : "GET")
        ).toUpperCase();

        if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
            const headers = new Headers(options.headers || {});
            headers.set("X-CSRF-Token", token);
            options = { ...options, headers };
        }
        return originalFetch(resource, options);
    };
})();
