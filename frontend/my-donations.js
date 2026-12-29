
const token = localStorage.getItem("access_token");
const donationsList = document.getElementById("donationsList");

if (!token) {
    window.location.href = "login.html";
} else {
    loadDonations();
}

// Fetch donations
async function loadDonations() {
    try {
        const response = await fetch("http://127.0.0.1:8000/my-donations", {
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
            displayDonations(result.donations);
        } else {
            donationsList.textContent =
                result.detail || "Unable to load donations.";
        }

    } catch (error) {
        donationsList.textContent = "Cannot connect to server.";
        console.error(error);
    }
}

// Format dates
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

// Display donations
function displayDonations(donations) {
    donationsList.innerHTML = "";

    if (!donations || donations.length === 0) {
        donationsList.innerHTML =
            "<p>You haven't donated any resources yet.</p>";
        return;
    }

    donations.forEach(donation => {
        const card = document.createElement("div");
        card.className = "donation-card";

        card.innerHTML = `
            <h3>${donation.resource_name || "Resource"}</h3>

            ${
                donation.image_path
                ? `<img
                    src="http://127.0.0.1:8000/uploads/${encodeURIComponent(donation.image_path)}"
                    alt="${donation.resource_name || "Donation"}"
                    class="donation-image"
                >`
                : "<p>No image uploaded.</p>"
            }

            <p><strong>Category:</strong> ${donation.category}</p>

            <p><strong>Description:</strong>
                ${donation.description || "Not provided"}
            </p>

            <p><strong>Quantity:</strong>
                ${donation.quantity} ${donation.unit || ""}
            </p>

            <p><strong>Condition:</strong>
                ${donation.item_condition || "Not specified"}
            </p>

            <p><strong>Pickup Location:</strong>
                ${donation.pickup_location || "Not specified"}
            </p>

            <p><strong>Donation Status:</strong>
                <span class="status">${donation.status || "Not specified"}</span>
            </p>

            <p><strong>Verification Status:</strong>
                <span class="status">
                    ${donation.verification_status || "Pending"}
                </span>
            </p>

            <p><strong>Date Submitted:</strong>
                ${formatDate(donation.created_at)}
            </p>

            <p><strong>Expiry Date:</strong>
                ${formatDate(donation.expiry_date)}
            </p>
        `;

        donationsList.appendChild(card);

        // Edit button
        const editBtn = document.createElement("button");
        editBtn.textContent = "Edit";
        editBtn.className = "edit-btn";

        editBtn.addEventListener("click", function() {
            window.location.href =
                `edit-donation.html?id=${donation.offer_id}`;
        });

        card.appendChild(editBtn);

        // Delete button
        const deleteBtn = document.createElement("button");
        deleteBtn.textContent = "Delete";
        deleteBtn.className = "delete-btn";

        deleteBtn.addEventListener("click", function() {
            deleteDonation(donation.offer_id);
        });

        card.appendChild(deleteBtn);
    });
}

// Back to dashboard
document.getElementById("backBtn").addEventListener("click", function() {
    window.location.href = "dashboard.html";
});

// Delete donation
async function deleteDonation(offerId) {
    const confirmDelete = confirm(
        "Are you sure you want to delete this donation?"
    );

    if (!confirmDelete) {
        return;
    }

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/resource-offers/${offerId}`,
            {
                method: "DELETE",
                headers: {
                    "Authorization": "Bearer " + token
                }
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Donation deleted successfully!");
            loadDonations();
        } else {
            alert(result.detail || "Unable to delete donation.");
        }

    } catch (error) {
        alert("Cannot connect to server.");
        console.error(error);
    }
}
