-- Stored procedure
CREATE PROCEDURE GetUserById(IN user_id INT)
BEGIN
    SELECT * FROM users WHERE id = user_id;
END;

-- Function
CREATE FUNCTION CalculateTotal(price DECIMAL(10,2), quantity INT)
RETURNS DECIMAL(10,2)
BEGIN
    RETURN price * quantity;
END;

-- Trigger
CREATE TRIGGER update_timestamp
BEFORE UPDATE ON users
FOR EACH ROW
BEGIN
    SET NEW.updated_at = NOW();
END;

