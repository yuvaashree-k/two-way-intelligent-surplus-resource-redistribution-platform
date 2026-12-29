
const token = localStorage.getItem("access_token");

const profileDetails = document.getElementById("profileDetails");
const logoutButton = document.getElementById("logoutButton");
const backButton = document.getElementById("backButton");

// Check login
if (!token) {
    window.location.href = "login.html";
} else {

    // Fetch logged-in user's profile
    fetch("http://127.0.0.1:8000/profile", {
        method: "GET",
        headers: {
            "Authorization": `Bearer ${token}`
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Unable to load profile");
        }
        return response.json();
    })
    .then(data => {

        profileDetails.innerHTML = `
            <div class="profile-details">
                <p><strong>Name:</strong> ${data.name || "Not provided"}</p>
                <p><strong>Email:</strong> ${data.email || "Not provided"}</p>
                <p><strong>Phone:</strong> ${data.phone || "Not provided"}</p>
                <p><strong>Account Type:</strong> ${data.account_type || "Not provided"}</p>
                <p><strong>Organization:</strong> ${data.organization_name || "Not applicable"}</p>
                <p><strong>Verified:</strong> ${data.is_verified ? "Yes" : "No"}</p>
            </div>
        `;
    })
    .catch(error => {
        profileDetails.innerHTML = "Unable to load profile. Please try again.";
        console.error(error);
    });
}

// Back to dashboard
backButton.addEventListener("click", () => {
    window.location.href = "dashboard.html";
});

// Logout
logoutButton.addEventListener("click", () => {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
});
