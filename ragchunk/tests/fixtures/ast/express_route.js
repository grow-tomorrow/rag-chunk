const express = require('express');
const router = express.Router();

// Simple route
router.get('/api/users', async (req, res) => {
  res.json({ users: [] });
});

// Route with middleware
router.post('/api/discounts', authenticate, validateDiscount, async (req, res) => {
  const discount = req.body;
  res.json({ discount });
});

// Route with array of handlers
app.get('/api/products', [authMiddleware, rateLimit], getProducts);

module.exports = router;

