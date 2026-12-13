const { asyncHandler } = require('../middlewares/errorHandler');

function createUserController({ userService }) {
  return {
    deleteUser: asyncHandler(async (req, res) => {
      const id = parseInt(req.params.id, 10);
      if (isNaN(id) || id <= 0) return res.status(400).send('Bad Request');

      await userService.deleteUser(id);
      res.send('Usuário deletado');
    }),
  };
}

module.exports = { createUserController };
