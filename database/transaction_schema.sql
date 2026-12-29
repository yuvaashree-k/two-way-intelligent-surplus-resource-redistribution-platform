CREATE TABLE IF NOT EXISTS matches (
    match_id INT AUTO_INCREMENT PRIMARY KEY,
    offer_id INT NOT NULL,
    request_id INT NOT NULL,
    donor_id INT NOT NULL,
    receiver_id INT NOT NULL,
    matched_quantity DECIMAL(10, 2) NOT NULL,
    donor_response VARCHAR(20) DEFAULT 'PENDING',
    receiver_response VARCHAR(20) DEFAULT 'PENDING',
    match_status VARCHAR(20) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (offer_id) REFERENCES resource_offers(offer_id),
    FOREIGN KEY (request_id) REFERENCES resource_requests(request_id),
    FOREIGN KEY (donor_id) REFERENCES users(user_id),
    FOREIGN KEY (receiver_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    match_id INT NOT NULL UNIQUE,
    offer_id INT NOT NULL,
    request_id INT NOT NULL,
    donor_id INT NOT NULL,
    receiver_id INT NOT NULL,
    matched_quantity DECIMAL(10, 2) NOT NULL,
    actual_handed_quantity DECIMAL(10, 2) NULL,
    actual_received_quantity DECIMAL(10, 2) NULL,
    handover_location TEXT NULL,
    handover_datetime DATETIME NULL,
    handover_notes TEXT NULL,
    delivery_status VARCHAR(30) DEFAULT 'CONFIRMED',
    delay_or_cancel_reason TEXT NULL,
    receipt_confirmed_at DATETIME NULL,
    receipt_notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (offer_id) REFERENCES resource_offers(offer_id),
    FOREIGN KEY (request_id) REFERENCES resource_requests(request_id),
    FOREIGN KEY (donor_id) REFERENCES users(user_id),
    FOREIGN KEY (receiver_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    transaction_id INT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id)
);
