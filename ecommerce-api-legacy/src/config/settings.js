const settings = Object.freeze({
  port: Number(process.env.PORT ?? 3000),
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY ?? '',
  dbUser: process.env.DB_USER ?? '',
  dbPass: process.env.DB_PASS ?? '',
  smtpUser: process.env.SMTP_USER ?? '',
  dbPath: process.env.DB_PATH ?? ':memory:',
});

module.exports = { settings };
