
const token = localStorage.getItem("access_token");

const donationsContainer = document.getElementById("donationsContainer");
const totalDonations = document.getElementById("totalDonations");

if (!token) {
    window.location.href = "login.html";
} else {
    loadDonations();
}

async function loadDonations() {
    try {
        const response = await fetch("http://127.0.0.1:8000/admin/donations", {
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
            throw new Error("Failed to load donations");
        }

        const data = await response.json();

        totalDonations.textContent =
            "Total Donations: " + data.total_donations;

        donationsContainer.innerHTML = "";

        if (data.donations.length === 0) {
            donationsContainer.textContent = "No donations available.";
            return;
        }

        data.donations.forEach(donation => {
            const card = document.createElement("div");
            card.className = "donation-card";

            const details = [
                ["Resource", donation.resource_name || "Not provided"],
                ["Donor ID", donation.user_id],
                ["Category", donation.category],
                ["Description", donation.description || "Not provided"],
                ["Quantity", donation.quantity + " " + donation.unit],
                ["Condition", donation.item_condition || "Not provided"],
                ["Pickup Location", donation.pickup_location],
                ["Status", donation.status],
                ["Verification", donation.verification_status]
            ];

            
details.forEach(([label, value]) => {
    const p = document.createElement("p");
    p.textContent = label + ": " + value;
    card.appendChild(p);
});
// Display donation image
if (donation.image_path) {
    const image = document.createElement("img");

    image.src =
        `http://127.0.0.1:8000/uploads/${encodeURIComponent(donation.image_path)}`;

    image.alt = donation.resource_name || "Donation Image";
    image.className = "donation-image";

    card.appendChild(image);
} else {
    const noImage = document.createElement("p");
    noImage.textContent = "No image uploaded.";
    card.appendChild(noImage);
}
// Add Approve and Reject buttons
if (donation.verification_status === "PENDING") {

    const approveButton = document.createElement("button");
    approveButton.textContent = "Approve";

    approveButton.addEventListener("click", function () {
        updateDonationVerification(donation.offer_id, "APPROVED");
    });

    const rejectButton = document.createElement("button");
    rejectButton.textContent = "Reject";

    rejectButton.addEventListener("click", function () {
        updateDonationVerification(donation.offer_id, "REJECTED");
    });

    card.appendChild(approveButton);
    card.appendChild(rejectButton);
}

donationsContainer.appendChild(card);

        });

    } catch (error) {
        totalDonations.textContent = "Unable to load donations.";
        console.error(error);
    }
}

async function updateDonationVerification(offerId, status) {

    const confirmed = confirm(
        "Are you sure you want to " + status.toLowerCase() + " this donation?"
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            `http://127.0.0.1:8000/admin/resource-offers/${offerId}/verification`,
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
            alert(result.detail || "Unable to update donation.");
            return;
        }

        alert(result.message);
        loadDonations();

    } catch (error) {
        alert("Something went wrong while updating donation.");
        console.error(error);
    }
}

