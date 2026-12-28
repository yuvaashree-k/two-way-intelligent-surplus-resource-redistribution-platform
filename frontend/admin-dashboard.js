const token = localStorage.getItem("access_token");

const welcomeMessage = document.getElementById("welcomeMessage");
const logoutButton = document.getElementById("logoutButton");

if (!token) {
    window.location.href = "login.html";
} else {

    // Check logged-in user's profile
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

        if (profile.account_type !== "ADMIN") {
            window.location.href = "dashboard.html";
            return;
        }

        welcomeMessage.textContent = "Welcome, " + profile.name + "!";

        // Load dashboard statistics
        loadDashboardStats();
    })
    .catch(error => {
        localStorage.removeItem("access_token");
        window.location.href = "login.html";
    });
}


// Fetch dashboard statistics
async function loadDashboardStats() {

    try {
        const headers = {
            "Authorization": "Bearer " + token
        };

        const [usersResponse, donationsResponse, requestsResponse] =
            await Promise.all([
                fetch("http://127.0.0.1:8000/admin/users", { headers }),
                fetch("http://127.0.0.1:8000/admin/donations", { headers }),
                fetch("http://127.0.0.1:8000/admin/requests", { headers })
            ]);

        if (!usersResponse.ok || !donationsResponse.ok || !requestsResponse.ok) {
            throw new Error("Unable to fetch dashboard statistics");
        }

        const usersData = await usersResponse.json();
        const donationsData = await donationsResponse.json();
        const requestsData = await requestsResponse.json();

        document.getElementById("totalUsers").textContent =
            usersData.total_users;

        document.getElementById("totalDonations").textContent =
            donationsData.total_donations;

        document.getElementById("totalRequests").textContent =
            requestsData.total_requests;

        const pendingUsers = usersData.users.filter(
            user => !user.is_verified && user.account_type !== "ADMIN"
        ).length;

        const pendingDonations = donationsData.donations.filter(
            donation => donation.verification_status === "PENDING"
        ).length;

        const pendingRequests = requestsData.requests.filter(
            request => request.verification_status === "PENDING"
        ).length;

        document.getElementById("pendingVerifications").textContent =
            pendingUsers + pendingDonations + pendingRequests;

    } catch (error) {
        console.error(error);

        document.getElementById("totalUsers").textContent = "Error";
        document.getElementById("totalDonations").textContent = "Error";
        document.getElementById("totalRequests").textContent = "Error";
        document.getElementById("pendingVerifications").textContent = "Error";
    }
}


// Logout functionality
logoutButton.addEventListener("click", function() {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
});