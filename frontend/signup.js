const signupForm = document.getElementById("signupForm");
const message = document.getElementById("message");

signupForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const userData = {
        name: document.getElementById("name").value,
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
        phone: document.getElementById("phone").value || null,
        account_type: document.getElementById("account_type").value,
        organization_name: document.getElementById("organization_name").value || null,
        address: document.getElementById("address").value || null
    };

    try {
        const response = await fetch("http://127.0.0.1:8000/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(userData)
        });

        const result = await response.json();

        if (response.ok) {
            message.style.color = "green";
            message.textContent =
                "Registration successful! User ID: " + result.user_id;

            signupForm.reset();

        } else {
            message.style.color = "red";

            if (Array.isArray(result.detail)) {
                message.textContent = result.detail
                    .map(error => error.msg)
                    .join(", ");
            } else {
                message.textContent = result.detail || "Registration failed!";
            }
        }

    } catch (error) {
        message.style.color = "red";
        message.textContent =
            "Cannot connect to server. Please try again.";

        console.error(error);
    }
});