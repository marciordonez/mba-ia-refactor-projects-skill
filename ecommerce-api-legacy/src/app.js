const express = require('express');
const { settings } = require('./config/settings');
const { logger } = require('./utils/logger');
const { createDatabase, initDb } = require('./models/db');
const { createUserModel } = require('./models/UserModel');
const { createCourseModel } = require('./models/CourseModel');
const { createEnrollmentModel } = require('./models/EnrollmentModel');
const { createPaymentModel } = require('./models/PaymentModel');
const { createAuditModel } = require('./models/AuditModel');
const { createCheckoutService } = require('./services/CheckoutService');
const { createReportService } = require('./services/ReportService');
const { createUserService } = require('./services/UserService');
const { createCheckoutController } = require('./controllers/CheckoutController');
const { createAdminController } = require('./controllers/AdminController');
const { createUserController } = require('./controllers/UserController');
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createAdminRoutes } = require('./routes/adminRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { errorHandler } = require('./middlewares/errorHandler');

async function start() {
  const db = createDatabase(settings.dbPath);
  await initDb(db);

  const userModel = createUserModel(db);
  const courseModel = createCourseModel(db);
  const enrollmentModel = createEnrollmentModel(db);
  const paymentModel = createPaymentModel(db);
  const auditModel = createAuditModel(db);

  const checkoutService = createCheckoutService({
    db, courseModel, userModel, enrollmentModel, paymentModel, auditModel, logger,
  });
  const reportService = createReportService({ paymentModel });
  const userService = createUserService({ db, enrollmentModel, paymentModel, userModel });

  const checkoutController = createCheckoutController({ checkoutService });
  const adminController = createAdminController({ reportService });
  const userController = createUserController({ userService });

  const app = express();
  app.use(express.json());

  app.use(createCheckoutRoutes({ checkoutController }));
  app.use(createAdminRoutes({ adminController }));
  app.use(createUserRoutes({ userController }));

  app.use(errorHandler(logger));

  app.listen(settings.port, () => {
    logger.info(`LMS API rodando na porta ${settings.port}`);
  });
}

start().catch((err) => {
  console.error('Falha ao iniciar:', err);
  process.exit(1);
});
