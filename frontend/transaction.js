const API_BASE = "http://127.0.0.1:8000";
const token = localStorage.getItem("access_token");

if (!token) {
    window.location.href = "login.html";
}

function authHeaders() {
    return {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token
    };
}

function showBanner(msg, isError = false) {
    const banner = document.getElementById("statusBanner");
    banner.textContent = msg;
    banner.className = isError ? "banner error" : "banner";
    setTimeout(() => banner.classList.add("hidden"), 5000);
}

// Navigation
document.getElementById("dashboardBtn").addEventListener("click", () => {
    window.location.href = "dashboard.html";
});

document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
});

// Tab switching
document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");
    });
});

// Generate Test Match for Independent Testing
document.getElementById("seedBtn").addEventListener("click", async () => {
    try {
        const res = await fetch(`${API_BASE}/transactions/seed-sample`, {
            method: "POST",
            headers: authHeaders()
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to generate test match");
        showBanner("Sample match generated! Review it in Pending Matches below.");
        loadAllData();
    } catch (err) {
        showBanner(err.message, true);
    }
});

async function loadAllData() {
    await Promise.all([loadNotifications(), loadMatches(), loadTransactions()]);
}

// 1. Load Notifications
async function loadNotifications() {
    const res = await fetch(`${API_BASE}/notifications`, { headers: authHeaders() });
    if (!res.ok) return;
    const list = await res.json();

    const unread = list.filter(n => !n.is_read).length;
    document.getElementById("unreadCount").textContent = `${unread} Unread`;

    const ul = document.getElementById("notificationsList");
    if (list.length === 0) {
        ul.innerHTML = `<li class="empty-text">No notifications yet.</li>`;
        return;
    }

    ul.innerHTML = list.map(n => `
        <li class="notif-item ${n.is_read ? "" : "unread"}">
            <span>${n.message}</span>
            ${!n.is_read ? `<button class="btn-primary" onclick="markRead(${n.notification_id})">Mark Read</button>` : ""}
        </li>
    `).join("");
}

async function markRead(id) {
    await fetch(`${API_BASE}/notifications/${id}/read`, { method: "PUT", headers: authHeaders() });
    loadNotifications();
}

// 2. Load Matches
async function loadMatches() {
    const res = await fetch(`${API_BASE}/matches/my`, { headers: authHeaders() });
    if (!res.ok) return;
    const matches = await res.json();

    const pending = matches.filter(m => m.match_status === "PENDING");
    document.getElementById("matchCount").textContent = pending.length;

    const container = document.getElementById("matchesContainer");
    if (pending.length === 0) {
        container.innerHTML = `<p class="empty-text">No pending matches right now. Click "+ Generate Test Match" at the top to test!</p>`;
        return;
    }

    container.innerHTML = pending.map(m => {
        const myResponse = m.role === "DONOR" ? m.donor_response : m.receiver_response;
        return `
        <div class="txn-card">
            <div class="card-header">
                <span class="role-tag">Your Role: ${m.role}</span>
                <span class="status-pill">${m.match_status}</span>
            </div>
            <h3>Match #${m.match_id}: ${m.category} (${m.matched_quantity} ${m.unit})</h3>
            <p>${m.description}</p>
            <p><strong>Donor:</strong> ${m.donor_name} (${m.donor_response})</p>
            <p><strong>Receiver:</strong> ${m.receiver_name} (${m.receiver_response})</p>
            ${myResponse === "PENDING" ? `
                <div class="btn-row">
                    <button class="btn-primary" onclick="respondMatch(${m.match_id}, 'ACCEPTED')">Accept Match</button>
                    <button class="btn-danger" onclick="respondMatch(${m.match_id}, 'REJECTED')">Reject Match</button>
                </div>
            ` : `<p><em>You already responded: ${myResponse}. Waiting for the other party.</em></p>`}
        </div>`;
    }).join("");
}

async function respondMatch(matchId, action) {
    const res = await fetch(`${API_BASE}/matches/${matchId}/respond`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ action })
    });
    const data = await res.json();
    if (!res.ok) return showBanner(data.detail || "Error updating match", true);
    showBanner(data.message);
    loadAllData();
}

// 3. Load Active & Past Transactions
async function loadTransactions() {
    const res = await fetch(`${API_BASE}/transactions/my`, { headers: authHeaders() });
    if (!res.ok) return;
    const txns = await res.json();

    const closedStatuses = ["COMPLETED", "CANCELLED", "DISPUTED"];
    const active = txns.filter(t => !closedStatuses.includes(t.delivery_status));
    const history = txns.filter(t => closedStatuses.includes(t.delivery_status));

    document.getElementById("activeCount").textContent = active.length;
    document.getElementById("historyCount").textContent = history.length;

    renderActive(active);
    renderHistory(history);
}

function renderActive(list) {
    const container = document.getElementById("activeContainer");
    if (list.length === 0) {
        container.innerHTML = `<p class="empty-text">No active deliveries right now.</p>`;
        return;
    }

    container.innerHTML = list.map(t => `
        <div class="txn-card">
            <div class="card-header">
                <span class="role-tag">Role: ${t.role}</span>
                <span class="status-pill">${t.delivery_status}</span>
            </div>
            <h3>Transaction #${t.transaction_id}: ${t.category}</h3>
            <p><strong>Matched Qty:</strong> ${t.matched_quantity} ${t.unit}
               ${t.actual_handed_quantity !== null ? `(Handed: ${t.actual_handed_quantity} ${t.unit})` : ""}</p>
            <p><strong>Donor:</strong> ${t.donor_name} | <strong>Receiver:</strong> ${t.receiver_name}</p>
            <p><strong>Handover Location:</strong> ${t.handover_location || "Not scheduled yet"}</p>
            <p><strong>Handover Date/Time:</strong> ${t.handover_datetime ? new Date(t.handover_datetime).toLocaleString() : "Not set"}</p>
            ${t.delay_or_cancel_reason ? `<p style="color:#c62828;"><strong>Note/Reason:</strong> ${t.delay_or_cancel_reason}</p>` : ""}

            <!-- Handover Coordination Form -->
            <div class="form-box">
                <strong>Schedule / Update Handover</strong>
                <input type="text" id="loc-${t.transaction_id}" placeholder="Pickup/Handover Location" value="${t.handover_location || ""}">
                <input type="datetime-local" id="dt-${t.transaction_id}">
                <input type="text" id="notes-${t.transaction_id}" placeholder="Handover instructions (optional)" value="${t.handover_notes || ""}">
                <button class="btn-primary" onclick="saveHandover(${t.transaction_id})">Save Handover Details</button>
            </div>

            <!-- Delivery Stage Controls -->
            <div class="btn-row">
                ${t.role === "DONOR" ? `
                    <button class="btn-primary" onclick="markHandedOver(${t.transaction_id}, ${t.matched_quantity})">Mark Handed Over</button>
                ` : ""}
                <button class="btn-primary" onclick="updateStatus(${t.transaction_id}, 'DELIVERED')">Mark Delivered</button>
                <button class="btn-warning" onclick="reportDelayOrCancel(${t.transaction_id}, 'DELAYED')">Report Delay</button>
                <button class="btn-danger" onclick="reportDelayOrCancel(${t.transaction_id}, 'CANCELLED')">Cancel</button>
            </div>

            <!-- Receiver Receipt Confirmation -->
            ${t.role === "RECEIVER" ? `
                <div class="form-box">
                    <strong>Receiver Final Verification</strong>
                    <input type="number" id="recvQty-${t.transaction_id}" placeholder="Actual received quantity (${t.matched_quantity})" value="${t.actual_handed_quantity ?? t.matched_quantity}">
                    <textarea id="recvNotes-${t.transaction_id}" rows="2" placeholder="Condition notes or missing item details..."></textarea>
                    <div class="btn-row">
                        <button class="btn-primary" onclick="confirmReceipt(${t.transaction_id}, true)">Confirm Complete Receipt</button>
                        <button class="btn-danger" onclick="confirmReceipt(${t.transaction_id}, false)">Report Missing / Issue</button>
                    </div>
                </div>
            ` : ""}
        </div>
    `).join("");
}

function renderHistory(list) {
    const container = document.getElementById("historyContainer");
    if (list.length === 0) {
        container.innerHTML = `<p class="empty-text">No completed or cancelled transactions yet.</p>`;
        return;
    }

    container.innerHTML = list.map(t => `
        <div class="txn-card">
            <div class="card-header">
                <span class="role-tag">Role: ${t.role}</span>
                <span class="status-pill ${t.delivery_status}">${t.delivery_status}</span>
            </div>
            <h3>Transaction #${t.transaction_id}: ${t.category}</h3>
            <p><strong>Quantity:</strong> ${t.actual_handed_quantity ?? t.matched_quantity} / ${t.matched_quantity} ${t.unit}</p>
            <p><strong>Donor:</strong> ${t.donor_name} | <strong>Receiver:</strong> ${t.receiver_name}</p>
            ${t.receipt_notes ? `<p><strong>Receipt Notes:</strong> ${t.receipt_notes}</p>` : ""}
            ${t.delay_or_cancel_reason ? `<p><strong>Reason:</strong> ${t.delay_or_cancel_reason}</p>` : ""}
        </div>
    `).join("");
}

async function saveHandover(id) {
    const loc = document.getElementById(`loc-${id}`).value.trim();
    const dt = document.getElementById(`dt-${id}`).value;
    const notes = document.getElementById(`notes-${id}`).value.trim();

    if (!loc || !dt) return showBanner("Please enter both location and date/time.", true);

    const res = await fetch(`${API_BASE}/transactions/${id}/handover`, {
        method: "PUT",
        headers: authHeaders(),
        body: JSON.stringify({ handover_location: loc, handover_datetime: dt, handover_notes: notes })
    });
    const data = await res.json();
    if (!res.ok) return showBanner(data.detail || "Failed to update handover", true);
    showBanner(data.message);
    loadAllData();
}

async function markHandedOver(id, defaultQty) {
    const qtyInput = prompt("Enter actual quantity handed over (supports partial handovers):", defaultQty);
    if (qtyInput === null) return;
    await updateStatus(id, "HANDED_OVER", parseFloat(qtyInput));
}

async function reportDelayOrCancel(id, status) {
    const reason = prompt(`Enter reason for marking this transaction as ${status}:`);
    if (!reason) return;
    await updateStatus(id, status, null, reason);
}

async function updateStatus(id, delivery_status, actual_handed_quantity = null, reason = null) {
    const res = await fetch(`${API_BASE}/transactions/${id}/status`, {
        method: "PUT",
        headers: authHeaders(),
        body: JSON.stringify({ delivery_status, actual_handed_quantity, reason })
    });
    const data = await res.json();
    if (!res.ok) return showBanner(data.detail || "Status update failed", true);
    showBanner(data.message);
    loadAllData();
}

async function confirmReceipt(id, is_received_ok) {
    const actual_received_quantity = parseFloat(document.getElementById(`recvQty-${id}`).value);
    const receipt_notes = document.getElementById(`recvNotes-${id}`).value.trim();

    if (!is_received_ok && !receipt_notes) {
        return showBanner("Please describe the issue in the notes box before reporting.", true);
    }

    const res = await fetch(`${API_BASE}/transactions/${id}/confirm-receipt`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ is_received_ok, actual_received_quantity, receipt_notes })
    });
    const data = await res.json();
    if (!res.ok) return showBanner(data.detail || "Receipt confirmation failed", true);
    showBanner(data.message);
    loadAllData();
}

// Initial load
loadAllData();
