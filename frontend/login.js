
const loginForm = document.getElementById("loginForm");
const message = document.getElementById("message");

loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const loginData = {
        email: document.getElementById("email").value,
        password: document.getElementById("password").value
    };

    try {
        const response = await fetch("http://127.0.0.1:8000/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(loginData)
        });

        const result = await response.json();

        if (response.ok) {
            // Store the JWT token
            localStorage.setItem("access_token", result.access_token);

            message.style.color = "green";
            message.textContent = "Login successful! Welcome, " + result.name;
            const profileResponse = await fetch("http://127.0.0.1:8000/profile", {
    method: "GET",
    headers: {
        "Authorization": "Bearer " + result.access_token
    }
});

const profile = await profileResponse.json();

if (profileResponse.ok) {
    message.textContent = "Welcome, " + profile.name +
        "! Account Type: " + profile.account_type;
    if (profile.account_type === "ADMIN") {
    window.location.href = "admin-dashboard.html";
} else {
    window.location.href = "dashboard.html";
}

} else {
    message.textContent = "Profile access failed!";
}

        } else {
            message.style.color = "red";
            message.textContent = result.detail || "Invalid email or password!";
        }

    } catch (error) {
        message.style.color = "red";
        message.textContent = "Cannot connect to server!";
        console.error(error);
    }
});
