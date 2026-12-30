// Hospital Management System JavaScript

document.addEventListener("DOMContentLoaded", function () {

    // Confirm before deleting records
    const deleteButtons = document.querySelectorAll(
        "[data-confirm-delete]"
    );

    deleteButtons.forEach(function (button) {
        button.addEventListener("click", function (event) {
            const confirmed = confirm(
                "Are you sure you want to continue?"
            );

            if (!confirmed) {
                event.preventDefault();
            }
        });
    });

    // Automatically hide only alerts marked for dismissal
    const alerts = document.querySelectorAll(
        ".alert[data-auto-dismiss]"
    );

    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.display = "none";
        }, 5000);
    });

});
