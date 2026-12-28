const donateForm = document.getElementById("donateForm");
const message = document.getElementById("message");

donateForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const token = localStorage.getItem("access_token");

    if (!token) {
        alert("Please login first!");
        window.location.href = "login.html";
        return;
    }

    const donationData = {
        resource_name: document.getElementById("resource_name").value,
        category: document.getElementById("category").value,
        description: document.getElementById("description").value,
        quantity: parseFloat(document.getElementById("quantity").value),
        unit: document.getElementById("unit").value,
        item_condition: document.getElementById("item_condition").value,
        expiry_date: document.getElementById("expiry_date").value || null,
        pickup_location: document.getElementById("pickup_location").value
    };

    try {
        const response = await fetch("http://127.0.0.1:8000/resource-offers", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify(donationData)
        });

        const result = await response.json();

        if (response.ok) {
            message.style.color = "green";
            message.textContent =
                "Donation submitted successfully! Offer ID: " + result.offer_id;

            donateForm.reset();
        } else {
            message.style.color = "red";
            message.textContent = result.detail || "Donation submission failed.";
        }

    } catch (error) {
        message.style.color = "red";
        message.textContent = "Cannot connect to server!";
        console.error(error);
    }
});