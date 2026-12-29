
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

    const imageInput = document.getElementById("resource_image");
    const selectedImage = imageInput.files[0] || null;

    let donationCreated = false;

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

        if (!response.ok) {
            message.style.color = "red";
            message.textContent =
                result.detail || "Donation submission failed.";
            return;
        }

        donationCreated = true;

        if (selectedImage) {
            const formData = new FormData();
            formData.append("image", selectedImage);

            const imageResponse = await fetch(
                `http://127.0.0.1:8000/resource-offers/${result.offer_id}/image`,
                {
                    method: "POST",
                    headers: {
                        "Authorization": "Bearer " + token
                    },
                    body: formData
                }
            );

            const imageResult = await imageResponse.json();

            if (!imageResponse.ok) {
                message.style.color = "red";
                message.textContent =
                    "Donation created, but image upload failed: " +
                    (imageResult.detail || "Unknown error");
                return;
            }
        }

        message.style.color = "green";
        message.textContent =
            "Donation submitted successfully! Offer ID: " + result.offer_id;

        donateForm.reset();

    } catch (error) {
        console.error(error);

        if (!donationCreated) {
            try {
                await saveOfflineSubmission("DONATION", {
                    ...donationData,
                    image: selectedImage
                });

                message.style.color = "orange";
                message.textContent =
                    "No internet connection. Donation saved on this device and waiting to sync.";

                donateForm.reset();

            } catch (storageError) {
                console.error(storageError);
                message.style.color = "red";
                message.textContent =
                    "Unable to submit or save donation offline.";
            }
        } else {
            message.style.color = "red";
            message.textContent =
                "Donation was created, but image upload failed. Please upload the image later.";
        }
    }
});
