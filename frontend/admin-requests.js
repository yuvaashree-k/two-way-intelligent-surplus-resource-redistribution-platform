
const token = localStorage.getItem("access_token");

const requestsContainer = document.getElementById("requestsContainer");
const totalRequests = document.getElementById("totalRequests");

if (!token) {
    window.location.href = "login.html";
} else {
    loadRequests();
}

async function loadRequests() {
    try {
        const response = await fetch("http://127.0.0.1:8000/admin/requests", {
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
            throw new Error("Failed to load requests");
        }

        const data = await response.json();

        totalRequests.textContent =
            "Total Requests: " + data.total_requests;

        requestsContainer.innerHTML = "";

        if (data.requests.length === 0) {
            requestsContainer.textContent = "No resource requests available.";
            return;
        }

        data.requests.forEach(request => {
            const card = document.createElement("div");
            card.className = "request-card";

            const details = [
                ["Resource", request.resource_name || "Not provided"],
                ["Requester ID", request.user_id],
                ["Category", request.category],
                ["Description", request.description || "Not provided"],
                ["Quantity", request.quantity + " " + request.unit],
                ["Urgency", request.urgency],
                ["Required By", request.required_by || "Not specified"],
                ["Delivery Location", request.delivery_location],
                ["Status", request.status],
                ["Verification", request.verification_status]
            ];

           details.forEach(([label, value]) => {
    const p = document.createElement("p");
    p.textContent = label + ": " + value;
    card.appendChild(p);
});

// Create Approve and Reject buttons
if (request.verification_status === "PENDING") {

    const approveButton = document.createElement("button");
    approveButton.textContent = "Approve";

    approveButton.addEventListener("click", function () {
        updateRequestVerification(request.request_id, "APPROVED");
    });

    const rejectButton = document.createElement("button");
    rejectButton.textContent = "Reject";

    rejectButton.addEventListener("click", function () {
        updateRequestVerification(request.request_id, "REJECTED");
    });

    card.appendChild(approveButton);
    card.appendChild(rejectButton);
}

requestsContainer.appendChild(card);
        });

    } catch (error) {
        totalRequests.textContent = "Unable to load requests.";
        console.error(error);
    }
}
async function updateRequestVerification(requestId, status) {
    const confirmed = confirm(
        "Are you sure you want to " + status.toLowerCase() + " this request?"
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/admin/resource-requests/${requestId}/verification`,
            {
                method: "PUT",
                headers: {
                    "Authorization": "Bearer " + token,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    verification_status: status
                })
            }
        );

        const result = await response.json();

        if (!response.ok) {
            alert(result.detail || "Unable to update request.");
            return;
        }

        alert(result.message);
        loadRequests();

    } catch (error) {
        alert("Something went wrong while updating the request.");
        console.error(error);
    }
}
