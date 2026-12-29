
const token = localStorage.getItem("access_token");
const welcomeMessage = document.getElementById("welcomeMessage");
const message = document.getElementById("message");

// Check whether the user is logged in
if (!token) {
    window.location.href = "login.html";
} else {
    loadProfile();
}

// Get logged-in user's profile
async function loadProfile() {
    try {
        const response = await fetch("http://127.0.0.1:8000/profile", {
            method: "GET",
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "login.html";
            return;
        }

        const user = await response.json();

        if (response.ok) {
            welcomeMessage.textContent = "Welcome, " + user.name + "!";
        }

    } catch (error) {
        message.textContent = "Unable to connect to server.";
        console.error(error);
    }
}

// Donate button
document.getElementById("donateBtn").addEventListener("click", function() {
    window.location.href = "donate.html";
});

// Receive button
document.getElementById("receiveBtn").addEventListener("click", function() {
    message.textContent = "Receiver section will be available soon!";
});

// Logout button
document.getElementById("logoutBtn").addEventListener("click", function() {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
});
document.getElementById("transactionsBtn").addEventListener("click", function() {
    window.location.href = "transaction.html";
});
