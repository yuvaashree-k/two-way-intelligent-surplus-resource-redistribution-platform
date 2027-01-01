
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

        loadDashboardStats();
    })
    .catch(error => {
        console.error(error);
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

        const [
            usersResponse,
            donationsResponse,
            requestsResponse
        ] = await Promise.all([
            fetch("http://127.0.0.1:8000/admin/users", { headers }),
            fetch("http://127.0.0.1:8000/admin/donations", { headers }),
            fetch("http://127.0.0.1:8000/admin/requests", { headers })
        ]);

        if (
            !usersResponse.ok ||
            !donationsResponse.ok ||
            !requestsResponse.ok
        ) {
            throw new Error("Unable to fetch dashboard statistics");
        }

        const usersData = await usersResponse.json();
        const donationsData = await donationsResponse.json();
        const requestsData = await requestsResponse.json();

        const totalUsers = Number(usersData.total_users) || 0;
        const totalDonations = Number(donationsData.total_donations) || 0;
        const totalRequests = Number(requestsData.total_requests) || 0;

        // Update statistic cards
        document.getElementById("totalUsers").textContent = totalUsers;

        document.getElementById("totalDonations").textContent =
            totalDonations;

        document.getElementById("totalRequests").textContent =
            totalRequests;


        // Calculate pending verifications
        const pendingUsers = usersData.users.filter(
            user =>
                !user.is_verified &&
                user.account_type !== "ADMIN"
        ).length;

        const pendingDonations = donationsData.donations.filter(
            donation =>
                donation.verification_status === "PENDING"
        ).length;

        const pendingRequests = requestsData.requests.filter(
            request =>
                request.verification_status === "PENDING"
        ).length;

        const totalPending =
            pendingUsers +
            pendingDonations +
            pendingRequests;

        document.getElementById("pendingVerifications").textContent =
            totalPending;


        // Update activity bar graph
        updateActivityGraph(
            totalUsers,
            totalDonations,
            totalRequests
        );


        // Update verification graph
        updateVerificationGraph(
            totalPending,
            totalUsers + totalDonations + totalRequests
        );

    } catch (error) {

        console.error(error);

        document.getElementById("totalUsers").textContent = "Error";
        document.getElementById("totalDonations").textContent = "Error";
        document.getElementById("totalRequests").textContent = "Error";
        document.getElementById("pendingVerifications").textContent = "Error";

        document.getElementById("verificationSummary").textContent =
            "Unable to load statistics.";
    }
}


// Activity bar graph
function updateActivityGraph(users, donations, requests) {

    const values = [
        users,
        donations,
        requests
    ];

    const maximum = Math.max(...values, 1);

    const bars = [
        {
            bar: "usersBar",
            value: "usersBarValue",
            amount: users
        },
        {
            bar: "donationsBar",
            value: "donationsBarValue",
            amount: donations
        },
        {
            bar: "requestsBar",
            value: "requestsBarValue",
            amount: requests
        }
    ];

    bars.forEach(item => {

        const percentage = item.amount === 0
            ? 0
            : Math.max((item.amount / maximum) * 100, 3);

        document.getElementById(item.bar).style.height =
            percentage + "%";

        document.getElementById(item.value).textContent =
            item.amount;
    });
}


// Verification circle graph
function updateVerificationGraph(pending, total) {

    const percentage = total > 0
        ? Math.round((pending / total) * 100)
        : 0;

    const circle = document.getElementById("verificationCircle");

    document.getElementById("verificationPercentage").textContent =
        percentage + "%";

    circle.style.background = `
        conic-gradient(
            #b4a16c 0deg ${percentage * 3.6}deg,
            #edf0e8 ${percentage * 3.6}deg 360deg
        )
    `;

    document.getElementById("verificationSummary").textContent =
        pending + " pending verifications across users, donations and requests.";
}


// Logout functionality
logoutButton.addEventListener("click", function() {

    localStorage.removeItem("access_token");

    window.location.href = "login.html";
});
