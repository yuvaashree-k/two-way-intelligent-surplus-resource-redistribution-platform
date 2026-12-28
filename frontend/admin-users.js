
const token = localStorage.getItem("access_token");

const usersContainer = document.getElementById("usersContainer");
const totalUsers = document.getElementById("totalUsers");

// Check whether admin is logged in
if (!token) {
    window.location.href = "login.html";
} else {
    loadUsers();
}

// Fetch all registered users
async function loadUsers() {
    try {
        const response = await fetch("http://127.0.0.1:8000/admin/users", {
            method: "GET",
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        if (response.status === 401 || response.status === 403) {
            alert("Access denied. Admin login required.");
            window.location.href = "login.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load users");
        }

        const data = await response.json();

        totalUsers.textContent = "Total Registered Users: " + data.total_users;

        usersContainer.innerHTML = "";

        data.users.forEach(user => {
            const userCard = document.createElement("div");
            userCard.className = "user-card";

            const name = document.createElement("h3");
            name.textContent = user.name;

            const email = document.createElement("p");
            email.textContent = "Email: " + user.email;

            const accountType = document.createElement("p");
            accountType.textContent = "Account Type: " + user.account_type;

            const phone = document.createElement("p");
            phone.textContent = "Phone: " + (user.phone || "Not provided");

            const verification = document.createElement("p");
verification.textContent = "Verification: " +
    (user.is_verified ? "Verified" : "Pending");

const verifyButton = document.createElement("button");

verifyButton.textContent = user.is_verified ? "Unverify" : "Verify";

verifyButton.addEventListener("click", async function () {
    const newStatus = !user.is_verified;

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/admin/users/${user.user_id}/verification`,
            {
                method: "PUT",
                headers: {
                    "Authorization": "Bearer " + token,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    is_verified: newStatus
                })
            }
        );

        const result = await response.json();

        if (!response.ok) {
            alert(result.detail || "Verification update failed.");
            return;
        }

        alert(result.message);
        loadUsers();

    } catch (error) {
        alert("Unable to update verification.");
        console.error(error);
    }
});

            userCard.appendChild(name);
            userCard.appendChild(email);
            userCard.appendChild(accountType);
            userCard.appendChild(phone);
            userCard.appendChild(verification);
            if (user.account_type !== "ADMIN") {
                userCard.appendChild(verifyButton);
            }

            usersContainer.appendChild(userCard);
        });

    } catch (error) {
        totalUsers.textContent = "Unable to load users.";
        console.error(error);
    }
}
