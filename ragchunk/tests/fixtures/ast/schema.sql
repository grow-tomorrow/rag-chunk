-- Create table
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create view
CREATE VIEW active_users AS
SELECT * FROM users WHERE created_at > DATE_SUB(NOW(), INTERVAL 30 DAY);

-- Create index
CREATE INDEX idx_username ON users(username);

-- Create constraint
ALTER TABLE users ADD CONSTRAINT chk_email CHECK (email LIKE '%@%');

