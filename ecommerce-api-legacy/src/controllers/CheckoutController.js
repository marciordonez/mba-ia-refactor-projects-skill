const { asyncHandler } = require('../middlewares/errorHandler');

function createCheckoutController({ checkoutService }) {
  return {
    checkout: asyncHandler(async (req, res) => {
      const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;

      if (!name || !email || !courseId || !cardNumber) {
        return res.status(400).send('Bad Request');
      }

      const parsedCourseId = parseInt(courseId, 10);
      if (isNaN(parsedCourseId) || parsedCourseId <= 0) {
        return res.status(400).send('Bad Request');
      }

      const result = await checkoutService.checkout({
        name, email, password, courseId: parsedCourseId, cardNumber,
      });

      res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
    }),
  };
}

module.exports = { createCheckoutController };
