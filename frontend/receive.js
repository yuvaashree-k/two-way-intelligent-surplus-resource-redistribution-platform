
const receiveForm = document.getElementById("receiveForm");
const message = document.getElementById("message");

// Submit resource request
receiveForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const token = localStorage.getItem("access_token");

    if (!token) {
        alert("Please login first!");
        window.location.href = "login.html";
        return;
    }

    const requestData = {
        resource_name: document.getElementById("resource_name").value,
        category: document.getElementById("category").value,
        description: document.getElementById("description").value,
        quantity: parseFloat(document.getElementById("quantity").value),
        unit: document.getElementById("unit").value || null,
        urgency: document.getElementById("urgency").value,
        required_by: document.getElementById("required_by").value || null,
        delivery_location: document.getElementById("delivery_location").value
    };

    try {
        const response = await fetch("http://127.0.0.1:8000/resource-requests", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify(requestData)
        });

        const result = await response.json();

        if (response.ok) {
            message.style.color = "green";
            message.textContent =
                "Resource request submitted successfully! Request ID: " +
                result.request_id;

            receiveForm.reset();

        } else {
            message.style.color = "red";

            if (Array.isArray(result.detail)) {
                message.textContent = result.detail
                    .map(error => error.msg)
                    .join(", ");
            } else {
                message.textContent =
                    result.detail || "Request submission failed.";
            }
        }

    } catch (error) {
        console.error(error);

        try {
            await saveOfflineSubmission("REQUEST", requestData);

            message.style.color = "orange";
            message.textContent =
                "No internet connection. Resource request saved on this device and waiting to sync.";

            receiveForm.reset();

        } catch (storageError) {
            console.error(storageError);
            message.style.color = "red";
            message.textContent =
                "Unable to submit or save request offline.";
        }
    }
});

// Back to dashboard
document.getElementById("backBtn").addEventListener("click", function() {
    window.location.href = "dashboard.html";
});
