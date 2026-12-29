
const DB_NAME = "SurplusResourceDB";
const DB_VERSION = 1;

let db;

// Open IndexedDB
function openOfflineDB() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open(DB_NAME, DB_VERSION);

        request.onupgradeneeded = function(event) {
            db = event.target.result;

            if (!db.objectStoreNames.contains("offline_submissions")) {
                db.createObjectStore("offline_submissions", {
                    keyPath: "id",
                    autoIncrement: true
                });
            }
        };

        request.onsuccess = function(event) {
            db = event.target.result;
            resolve(db);
        };

        request.onerror = function() {
            reject(request.error);
        };
    });
}

// Save donation or request locally
async function saveOfflineSubmission(type, data) {
    const database = await openOfflineDB();

    return new Promise((resolve, reject) => {
        const transaction = database.transaction(
            ["offline_submissions"],
            "readwrite"
        );

        const store = transaction.objectStore("offline_submissions");

        store.add({
            type: type,
            data: data,
            status: "PENDING",
            created_at: new Date().toISOString()
        });

        transaction.oncomplete = () => resolve();
        transaction.onerror = () => reject(transaction.error);
    });
}

// Get pending submissions
async function getPendingSubmissions() {
    const database = await openOfflineDB();

    return new Promise((resolve, reject) => {
        const transaction = database.transaction(
            ["offline_submissions"],
            "readonly"
        );

        const store = transaction.objectStore("offline_submissions");
        const request = store.getAll();

        request.onsuccess = () => {
            resolve(
                request.result.filter(item => item.status === "PENDING")
            );
        };

        request.onerror = () => reject(request.error);
    });
}

// Delete successfully synced submission
async function deleteOfflineSubmission(id) {
    const database = await openOfflineDB();

    return new Promise((resolve, reject) => {
        const transaction = database.transaction(
            ["offline_submissions"],
            "readwrite"
        );

        transaction.objectStore("offline_submissions").delete(id);

        transaction.oncomplete = () => resolve();
        transaction.onerror = () => reject(transaction.error);
    });
}

// Prevent simultaneous sync attempts
let syncInProgress = false;

// Automatically sync pending submissions
async function syncOfflineSubmissions() {
    if (!navigator.onLine || syncInProgress) {
        return;
    }

    const token = localStorage.getItem("access_token");

    if (!token) {
        return;
    }

    syncInProgress = true;

    try {
        const pendingItems = await getPendingSubmissions();

        for (const item of pendingItems) {
            if (!navigator.onLine) {
                break;
            }

            try {
                let response;

                // Sync donation
                if (item.type === "DONATION") {
                    const donationData = { ...item.data };
                    const selectedImage = donationData.image;

                    delete donationData.image;

                    response = await fetch(
                        "http://127.0.0.1:8000/resource-offers",
                        {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json",
                                "Authorization": "Bearer " + token
                            },
                            body: JSON.stringify(donationData)
                        }
                    );

                    if (!response.ok) {
                        console.error("Donation sync failed:", item.id);
                        continue;
                    }

                    const result = await response.json();

                    // Upload donation image if available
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

                        if (!imageResponse.ok) {
                            console.error(
                                "Donation image sync failed:",
                                item.id
                            );
                            continue;
                        }
                    }
                }

                // Sync resource request
                else if (item.type === "REQUEST") {
                    response = await fetch(
                        "http://127.0.0.1:8000/resource-requests",
                        {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json",
                                "Authorization": "Bearer " + token
                            },
                            body: JSON.stringify(item.data)
                        }
                    );

                    if (!response.ok) {
                        console.error("Request sync failed:", item.id);
                        continue;
                    }
                }

                else {
                    console.error("Unknown submission type:", item.type);
                    continue;
                }

                // Delete only after successful submission
                await deleteOfflineSubmission(item.id);

                console.log("Offline submission synced:", item.id);

            } catch (error) {
                console.error(
                    "Sync failed for item:",
                    item.id,
                    error
                );
            }
        }

    } catch (error) {
        console.error("Unable to retrieve offline submissions:", error);

    } finally {
        syncInProgress = false;
    }
}

// Sync when internet returns
window.addEventListener("online", syncOfflineSubmissions);

// Check for pending submissions when page loads
window.addEventListener("load", syncOfflineSubmissions);
