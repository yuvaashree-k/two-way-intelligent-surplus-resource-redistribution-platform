
const token = localStorage.getItem("access_token");

const totalTransactions = document.getElementById("totalTransactions");
const transactionsContainer = document.getElementById("transactionsContainer");

// Check admin login
if (!token) {
    window.location.href = "login.html";
} else {
    loadTransactions();
}

async function loadTransactions() {
    try {
        const response = await fetch(
            "http://127.0.0.1:8000/admin/transactions",
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (response.status === 401 || response.status === 403) {
            alert("Only logged-in admins can access this page.");
            window.location.href = "login.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load transactions");
        }

        const data = await response.json();

        totalTransactions.textContent =
            `Total Transactions: ${data.total_transactions}`;

        transactionsContainer.innerHTML = "";

        if (data.transactions.length === 0) {
            transactionsContainer.innerHTML = `
                <div class="empty-message">
                    <h3>No Transactions Yet</h3>
                    <p>Confirmed matches will appear here once the matching system creates them.</p>
                </div>
            `;
            return;
        }

        data.transactions.forEach(transaction => {
            const card = document.createElement("div");
            card.className = "transaction-card";

            card.innerHTML = `
                <h3>Transaction #${transaction.transaction_id}</h3>
                <p><strong>Offer ID:</strong> ${transaction.offer_id}</p>
                <p><strong>Request ID:</strong> ${transaction.request_id}</p>
                <p><strong>Matched Quantity:</strong> ${transaction.matched_quantity}</p>
                <p><strong>Match Status:</strong>
                    <span class="status">${transaction.match_status}</span>
                </p>
                <p><strong>Delivery Status:</strong>
                    <span class="status">${transaction.delivery_status}</span>
                </p>
                <p><strong>Created At:</strong> ${transaction.created_at || "N/A"}</p>
            `;

            transactionsContainer.appendChild(card);
        });

    } catch (error) {
        console.error(error);
        totalTransactions.textContent = "Unable to load transactions";
        transactionsContainer.innerHTML = `
            <div class="empty-message">
                Failed to load transaction records. Please try again.
            </div>
        `;
    }
}
