const { Router } = require('express');

function createAdminRoutes({ adminController }) {
  const router = Router();
  router.get('/api/admin/financial-report', adminController.financialReport);
  return router;
}

module.exports = { createAdminRoutes };
