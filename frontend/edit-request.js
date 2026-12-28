const token = localStorage.getItem("access_token");
const params = new URLSearchParams(window.location.search);
const requestId = params.get("id");

const form = document.getElementById("editRequestForm");
const message = document.getElementById("message");

if (!token) {
    window.location.href = "login.html";
} else if (!requestId) {
    message.textContent = "Request ID is missing.";
} else {
    loadRequest();
}

// Load existing request details
async function loadRequest() {
    try {
        const response = await fetch("http://127.0.0.1:8000/my-requests", {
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

        if (!response.ok) {
            message.textContent = result.detail || "Unable to load request.";
            return;
        }

        const request = result.requests.find(
            item => item.request_id == requestId
        );

        if (!request) {
            message.textContent = "Request not found.";
            return;
        }

        document.getElementById("resource_name").value = request.resource_name || "";
        document.getElementById("category").value = request.category || "";
        document.getElementById("description").value = request.description || "";
        document.getElementById("quantity").value = request.quantity || "";
        document.getElementById("unit").value = request.unit || "";
        document.getElementById("urgency").value = request.urgency || "MEDIUM";
        document.getElementById("delivery_location").value = request.delivery_location || "";

        if (request.required_by) {
            document.getElementById("required_by").value =
                request.required_by.slice(0, 16);
        }

    } catch (error) {
        message.textContent = "Cannot connect to server.";
        console.error(error);
    }
}

// Save updated request
form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const updatedData = {
        resource_name: document.getElementById("resource_name").value,
        category: document.getElementById("category").value,
        description: document.getElementById("description").value,
        quantity: parseFloat(document.getElementById("quantity").value),
        unit: document.getElementById("unit").value,
        urgency: document.getElementById("urgency").value,
        required_by: document.getElementById("required_by").value || null,
        delivery_location: document.getElementById("delivery_location").value
    };

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/resource-requests/${requestId}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + token
                },
                body: JSON.stringify(updatedData)
            }
        );

        const result = await response.json();

        if (response.ok) {
            message.textContent = "Resource request updated successfully!";
        } else {
            message.textContent = result.detail || "Unable to update request.";
        }

    } catch (error) {
        message.textContent = "Cannot connect to server.";
        console.error(error);
    }
});

// Back button
document.getElementById("backBtn").addEventListener("click", function() {
    window.location.href = "my-requests.html";
});