// QuickBite - small helpers for the interface (no frameworks needed)
document.addEventListener("DOMContentLoaded", function () {
  // Login page: click a demo account to fill in the form
  document.querySelectorAll("[data-demo]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.getElementById("email").value = btn.dataset.demo;
      document.getElementById("password").value = "demo123";
      document.getElementById("login-form").submit();
    });
  });

  // Register page: show restaurant fields only for restaurant accounts
  var restaurantFields = document.getElementById("restaurant-fields");
  if (restaurantFields) {
    document.querySelectorAll("input[name=role]").forEach(function (radio) {
      radio.addEventListener("change", function () {
        restaurantFields.hidden = radio.value !== "restaurant";
      });
    });
  }

  // Checkout page: show the card number field only when paying by card
  var cardField = document.getElementById("card-field");
  if (cardField) {
    document.querySelectorAll("input[name=payment_method]").forEach(function (radio) {
      radio.addEventListener("change", function () {
        cardField.hidden = radio.value !== "card";
      });
    });
    // format the card number as 4242 4242 4242 4242
    var card = document.getElementById("card_number");
    card.addEventListener("input", function () {
      var digits = card.value.replace(/\D/g, "").slice(0, 16);
      card.value = digits.replace(/(.{4})/g, "$1 ").trim();
    });
  }

  // Menu form: preview an uploaded photo, and un-select the gallery photo
  var photoInput = document.getElementById("photo-input");
  if (photoInput) {
    photoInput.addEventListener("change", function () {
      var file = photoInput.files[0];
      if (!file) return;
      var preview = document.getElementById("photo-preview");
      preview.innerHTML = "";
      preview.style.backgroundImage = "url('" + URL.createObjectURL(file) + "')";
      document.querySelectorAll("input[name=image]").forEach(function (r) { r.checked = false; });
    });
  }

  // Ask before dangerous actions (delete, cancel)
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  // Hide flash messages after a few seconds
  document.querySelectorAll(".flash").forEach(function (el) {
    setTimeout(function () { el.style.transition = "opacity .4s, transform .4s"; el.style.opacity = "0"; el.style.transform = "translateY(-10px)"; }, 3200);
    setTimeout(function () { el.remove(); }, 3700);
  });
});
