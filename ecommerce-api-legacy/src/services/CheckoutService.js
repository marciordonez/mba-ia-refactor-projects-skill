const crypto = require('node:crypto');
const { promisify } = require('node:util');
const { NotFoundError, PaymentDeniedError } = require('../middlewares/errorHandler');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;
const VISA_BIN_PREFIX = '4';
const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

async function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = await scrypt(password, salt, KEY_LENGTH);
  return `${salt}:${derived.toString('hex')}`;
}

function processPayment(cardNumber) {
  return cardNumber.startsWith(VISA_BIN_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
}

function createCheckoutService({ db, courseModel, userModel, enrollmentModel, paymentModel, auditModel, logger }) {
  return {
    async checkout({ name, email, password, courseId, cardNumber }) {
      const course = await courseModel.findActiveById(courseId);
      if (!course) throw new NotFoundError('Curso não encontrado');

      const paymentStatus = processPayment(cardNumber);
      if (paymentStatus === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError('Pagamento recusado');

      return db.transaction(async () => {
        let user = await userModel.findByEmail(email);
        let userId;
        if (!user) {
          const hashedPassword = await hashPassword(password || '');
          userId = await userModel.create(name, email, hashedPassword);
        } else {
          userId = user.id;
        }

        const { lastID: enrollmentId } = await enrollmentModel.create(userId, courseId);
        await paymentModel.create(enrollmentId, course.price, paymentStatus);
        await auditModel.log(`Checkout curso ${courseId} por ${userId}`);

        logger.info(`Checkout concluído: enrollment ${enrollmentId}, usuário ${userId}, curso ${courseId}`);
        return { enrollmentId };
      });
    },
  };
}

module.exports = { createCheckoutService };
