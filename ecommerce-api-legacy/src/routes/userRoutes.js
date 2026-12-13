const { Router } = require('express');

function createUserRoutes({ userController }) {
  const router = Router();
  router.delete('/api/users/:id', userController.deleteUser);
  return router;
}

module.exports = { createUserRoutes };
