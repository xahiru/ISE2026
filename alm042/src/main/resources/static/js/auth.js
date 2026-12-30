(function () {
    "use strict";

    const loginTab = document.getElementById("tab-login");
    const registerTab = document.getElementById("tab-register");
    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");
    const message = document.getElementById("auth-message");

    function showMessage(text, type) {
        message.textContent = text || "";
        message.className = "message" + (type ? " " + type : "");
    }

    function showTab(name) {
        const isLogin = name === "login";
        loginTab.classList.toggle("active", isLogin);
        registerTab.classList.toggle("active", !isLogin);
        loginForm.classList.toggle("hidden", !isLogin);
        registerForm.classList.toggle("hidden", isLogin);
        showMessage("", "");
    }

    loginTab.addEventListener("click", function () { showTab("login"); });
    registerTab.addEventListener("click", function () { showTab("register"); });

    async function redirectIfAuthenticated() {
        if (!sessionStorage.getItem("ebrms_token")) {
            return;
        }
        try {
            const user = await Ebrms.api("/auth/me");
            Ebrms.saveUser(user);
            Ebrms.redirectByRole(user.role);
        } catch (error) {
            sessionStorage.removeItem("ebrms_token");
            sessionStorage.removeItem("ebrms_user");
        }
    }

    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        showMessage("Signing in...", "");
        const username = document.getElementById("login-username").value.trim();
        const password = document.getElementById("login-password").value;
        try {
            const auth = await Ebrms.api("/auth/login", {
                method: "POST",
                body: { username: username, password: password }
            });
            Ebrms.saveAuth(auth);
            showMessage("Signed in. Redirecting...", "success");
            Ebrms.redirectByRole(auth.user.role);
        } catch (error) {
            showMessage(error.message, "error");
        }
    });

    registerForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        showMessage("Creating account...", "");
        const username = document.getElementById("register-username").value.trim();
        const password = document.getElementById("register-password").value;
        try {
            await Ebrms.api("/auth/register", {
                method: "POST",
                body: {
                    username: username,
                    email: document.getElementById("register-email").value.trim(),
                    fullName: document.getElementById("register-full-name").value.trim(),
                    phone: document.getElementById("register-phone").value.trim(),
                    password: password
                }
            });
            const auth = await Ebrms.api("/auth/login", {
                method: "POST",
                body: { username: username, password: password }
            });
            Ebrms.saveAuth(auth);
            showMessage("Account created. Redirecting...", "success");
            Ebrms.redirectByRole(auth.user.role);
        } catch (error) {
            showMessage(error.message, "error");
        }
    });

    redirectIfAuthenticated();
})();
