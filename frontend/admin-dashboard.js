
const token = localStorage.getItem("access_token");

const welcomeMessage = document.getElementById("welcomeMessage");
const logoutButton = document.getElementById("logoutButton");

// Check whether the user is logged in
if (!token) {
    window.location.href = "login.html";
} else {

    // Get the logged-in user's profile
    fetch("http://127.0.0.1:8000/profile", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + token
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Authentication failed");
        }
        return response.json();
    })
    .then(profile => {

        // Only Admin can access this dashboard
        if (profile.account_type !== "ADMIN") {
            window.location.href = "dashboard.html";
            return;
        }

        welcomeMessage.textContent = "Welcome, " + profile.name + "!";

    })
    .catch(error => {
        localStorage.removeItem("access_token");
        window.location.href = "login.html";
    });
}

// Logout functionality
logoutButton.addEventListener("click", function() {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
});
