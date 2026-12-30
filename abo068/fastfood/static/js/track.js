/* Live order tracking: refreshes the status every 10 seconds and updates the
   animated stepper without reloading the page. */

(function () {
    "use strict";

    const result = document.getElementById("trackResult");
    const tracker = document.getElementById("liveTracker");
    if (!result || !tracker) return;

    const orderId = Number(result.dataset.orderId);
    const badge = document.getElementById("liveStatusBadge");
    const fill = document.getElementById("trackerFill");
    const steps = Array.from(tracker.querySelectorAll(".tracker-step"));
    let currentStatus = badge?.textContent.trim() || "Received";
    const checkIcon = '<svg aria-hidden="true"><use href="#i-check"></use></svg>';

    function setProgress(index) {
        if (index < 0) {
            window.location.reload();
            return;
        }
        const denominator = Math.max(steps.length - 1, 1);
        const percent = Math.min((index / denominator) * 100, 100);
        tracker.style.setProperty("--track-progress", `${percent}%`);

        steps.forEach((step, stepIndex) => {
            const complete = stepIndex < index;
            const current = stepIndex === index;
            step.classList.toggle("is-complete", complete);
            step.classList.toggle("is-current", current);
            const dot = step.querySelector(".tracker-dot");
            if (dot) {
                dot.innerHTML = complete ? checkIcon : String(stepIndex + 1);
            }
        });
    }

    function applyStatus(data) {
        if (!data || data.status === currentStatus) return;

        const oldStatus = currentStatus;
        currentStatus = data.status;

        if (data.status === "Cancelled") {
            if (window.CampusCrunch) {
                window.CampusCrunch.toast("This order has been cancelled.", "error");
            }
            window.setTimeout(() => window.location.reload(), 500);
            return;
        }

        if (badge) {
            badge.classList.remove(
                "status-received", "status-preparing", "status-ready",
                "status-completed", "status-cancelled"
            );
            badge.classList.add(`status-${data.status.toLowerCase()}`);
            badge.textContent = data.status;
        }

        setProgress(data.status_index);

        if (window.CampusCrunch) {
            window.CampusCrunch.toast(`Order is now ${data.status}.`, "info");
        }

        const title = document.querySelector(".track-result-head h2");
        if (title) title.dataset.lastStatus = data.status;

        console.info(`Order #${orderId}: ${oldStatus} → ${data.status}`);
    }

    async function refreshStatus() {
        if (document.hidden) return;
        try {
            const response = await fetch(`/api/orders/${orderId}/status`, {
                headers: { Accept: "application/json" }
            });
            if (!response.ok) return;
            const data = await response.json();
            applyStatus(data);
        } catch (error) {
            console.warn("Could not refresh order status:", error);
        }
    }

    requestAnimationFrame(() => {
        setProgress(Number(tracker.dataset.statusIndex));
    });

    window.setInterval(refreshStatus, 10000);
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) refreshStatus();
    });
})();
