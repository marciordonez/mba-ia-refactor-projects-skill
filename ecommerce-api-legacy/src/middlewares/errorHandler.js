class AppError extends Error {
  constructor(message, statusCode = 400) {
    super(message);
    this.statusCode = statusCode;
  }
}

class NotFoundError extends AppError {
  constructor(message) { super(message, 404); }
}

class PaymentDeniedError extends AppError {
  constructor(message) { super(message, 400); }
}

const asyncHandler = (fn) => (req, res, next) =>
  Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(logger) {
  // eslint-disable-next-line no-unused-vars
  return (err, req, res, next) => {
    if (err instanceof AppError) return res.status(err.statusCode).send(err.message);
    logger.error(err);
    return res.status(500).send('Erro interno');
  };
}

module.exports = { AppError, NotFoundError, PaymentDeniedError, asyncHandler, errorHandler };
