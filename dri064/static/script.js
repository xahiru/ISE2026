// The cart: dish id -> { name, price, qty }
const cart = {};

function money(n) {
  return "$" + n.toFixed(2);
}

function renderCart() {
  const list = document.getElementById("cart-list");
  list.innerHTML = "";
  let total = 0;
  let count = 0;

  for (const id in cart) {
    const item = cart[id];
    total += item.price * item.qty;
    count += item.qty;

    const li = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = item.qty + " x " + item.name;

    const right = document.createElement("span");
    right.innerHTML =
      money(item.price * item.qty) +
      ' <button class="qty-btn" data-minus="' + id + '" aria-label="Remove one">-</button>' +
      ' <button class="qty-btn" data-plus="' + id + '" aria-label="Add one">+</button>';

    li.appendChild(label);
    li.appendChild(right);
    list.appendChild(li);
  }

  document.getElementById("total").textContent = money(total);
  document.getElementById("count").textContent = count;
  document.getElementById("empty").hidden = count > 0;
}

// Add, plus and minus buttons
document.addEventListener("click", (e) => {
  const add = e.target.closest(".add");
  const plus = e.target.closest("[data-plus]");
  const minus = e.target.closest("[data-minus]");

  if (add) {
    const id = add.dataset.id;
    if (!cart[id]) {
      cart[id] = { name: add.dataset.name, price: parseFloat(add.dataset.price), qty: 0 };
    }
    cart[id].qty += 1;
    add.textContent = "Added!";
    setTimeout(() => (add.textContent = "Add to cart"), 900);
  }
  if (plus) {
    cart[plus.dataset.plus].qty += 1;
  }
  if (minus) {
    const id = minus.dataset.minus;
    cart[id].qty -= 1;
    if (cart[id].qty <= 0) delete cart[id];
  }
  if (add || plus || minus) renderCart();
});

// Breakfast / Lunch / Dinner filter
document.querySelectorAll(".filter").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".filter").forEach((b) => b.classList.remove("active"));
    button.classList.add("active");
    const wanted = button.dataset.filter;
    document.querySelectorAll(".card").forEach((card) => {
      card.style.display = wanted === "all" || card.dataset.category === wanted ? "" : "none";
    });
  });
});

// Send the order to Python
document.getElementById("order-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = document.getElementById("message");

  const items = {};
  for (const id in cart) items[id] = cart[id].qty;

  try {
    const response = await fetch("/order", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: document.getElementById("name").value,
        phone: document.getElementById("phone").value,
        address: document.getElementById("address").value,
        cart: items,
      }),
    });
    const data = await response.json();

    if (data.ok) {
      message.textContent = "Thank you! Order #" + data.number + " is received. Total: " + money(data.total);
      for (const id in cart) delete cart[id];
      document.getElementById("order-form").reset();
      renderCart();
    } else {
      message.textContent = data.message;
    }
  } catch (error) {
    message.textContent = "Something went wrong. Please try again.";
  }
});

renderCart();
