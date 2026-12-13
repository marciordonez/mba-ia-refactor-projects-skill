const { asyncHandler } = require('../middlewares/errorHandler');

function createAdminController({ reportService }) {
  return {
    financialReport: asyncHandler(async (req, res) => {
      const report = await reportService.getFinancialReport();
      res.json(report);
    }),
  };
}

module.exports = { createAdminController };
