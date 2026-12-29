
const token = localStorage.getItem("access_token");
const requestsList = document.getElementById("requestsList");

if (!token) {
    window.location.href = "login.html";
} else {
    loadRequests();
}

function formatDate(dateValue) {
    if (!dateValue) {
        return "Not specified";
    }

    const date = new Date(dateValue);

    if (isNaN(date.getTime())) {
        return "Not specified";
    }

    return date.toLocaleDateString("en-IN");
}

async function loadRequests() {
    try {
        const response = await fetch("http://127.0.0.1:8000/my-requests", {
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

        const result = await response.json();

        if (response.ok) {
            displayRequests(result.requests);
        } else {
            requestsList.textContent =
                result.detail || "Unable to load requests.";
        }

    } catch (error) {
        requestsList.textContent = "Cannot connect to server.";
        console.error(error);
    }
}

function displayRequests(requests) {
    requestsList.innerHTML = "";

    if (!requests || requests.length === 0) {
        requestsList.innerHTML =
            "<p>You haven't requested any resources yet.</p>";
        return;
    }

    requests.forEach(request => {
        const card = document.createElement("div");
        card.className = "request-card";

        card.innerHTML = `
            <h3>${request.resource_name || "Resource"}</h3>
            <p><strong>Category:</strong> ${request.category}</p>
            <p><strong>Description:</strong> ${request.description || "Not provided"}</p>
            <p><strong>Quantity:</strong> ${request.quantity} ${request.unit || ""}</p>
            <p><strong>Urgency:</strong> ${request.urgency}</p>
            <p><strong>Delivery Location:</strong> ${request.delivery_location || "Not specified"}</p>
            <p><strong>Status:</strong> <span class="status">${request.status}</span></p>

            <p><strong>Verification Status:</strong> ${request.verification_status || "Pending"}</p>
            <p><strong>Date Submitted:</strong> ${formatDate(request.created_at)}</p>
            <p><strong>Required By:</strong> ${formatDate(request.required_by)}</p>
        `;

        requestsList.appendChild(card);

        const deleteBtn = document.createElement("button");
        deleteBtn.textContent = "Delete";
        deleteBtn.className = "delete-btn";

        deleteBtn.addEventListener("click", function() {
            deleteRequest(request.request_id);
        });

        card.appendChild(deleteBtn);

        const editBtn = document.createElement("button");
        editBtn.textContent = "Edit";
        editBtn.className = "edit-btn";

        editBtn.addEventListener("click", function() {
            window.location.href = `edit-request.html?id=${request.request_id}`;
        });

        card.appendChild(editBtn);
    });
}

document.getElementById("backBtn").addEventListener("click", function() {
    window.location.href = "dashboard.html";
});

async function deleteRequest(requestId) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this resource request?"
    );

    if (!confirmDelete) {
        return;
    }

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/resource-requests/${requestId}`,
            {
                method: "DELETE",
                headers: {
                    "Authorization": "Bearer " + token
                }
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Resource request deleted successfully!");
            loadRequests();
        } else {
            alert(result.detail || "Unable to delete resource request.");
        }

    } catch (error) {
        alert("Cannot connect to server.");
        console.error(error);
    }
}
