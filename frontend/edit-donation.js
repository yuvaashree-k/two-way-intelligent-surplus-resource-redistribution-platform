const token = localStorage.getItem("access_token");
const params = new URLSearchParams(window.location.search);
const offerId = params.get("id");

const form = document.getElementById("editDonationForm");
const message = document.getElementById("message");

if (!token) {
    window.location.href = "login.html";
} else if (!offerId) {
    message.textContent = "Donation ID is missing.";
} else {
    loadDonation();
}

// Load existing donation details
async function loadDonation() {
    try {
        const response = await fetch("http://127.0.0.1:8000/my-donations", {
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
            message.textContent = result.detail || "Unable to load donation.";
            return;
        }

        const donation = result.donations.find(
            item => item.offer_id == offerId
        );

        if (!donation) {
            message.textContent = "Donation not found.";
            return;
        }

        document.getElementById("resource_name").value = donation.resource_name || "";
        document.getElementById("category").value = donation.category || "";
        document.getElementById("description").value = donation.description || "";
        document.getElementById("quantity").value = donation.quantity || "";
        document.getElementById("unit").value = donation.unit || "";
        document.getElementById("item_condition").value = donation.item_condition || "";
        document.getElementById("pickup_location").value = donation.pickup_location || "";

    } catch (error) {
        message.textContent = "Cannot connect to server.";
        console.error(error);
    }
}

// Save updated donation
form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const updatedData = {
        resource_name: document.getElementById("resource_name").value,
        category: document.getElementById("category").value,
        description: document.getElementById("description").value,
        quantity: parseFloat(document.getElementById("quantity").value),
        unit: document.getElementById("unit").value,
        item_condition: document.getElementById("item_condition").value,
        pickup_location: document.getElementById("pickup_location").value
    };

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/resource-offers/${offerId}`,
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
            message.textContent = "Donation updated successfully!";
        } else {
            message.textContent = result.detail || "Unable to update donation.";
        }

    } catch (error) {
        message.textContent = "Cannot connect to server.";
        console.error(error);
    }
});

// Back button
document.getElementById("backBtn").addEventListener("click", function() {
    window.location.href = "my-donations.html";
});