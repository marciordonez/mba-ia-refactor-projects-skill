const sqlite3 = require('sqlite3').verbose();
const crypto = require('node:crypto');
const { promisify } = require('node:util');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;

async function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = await scrypt(password, salt, KEY_LENGTH);
  return `${salt}:${derived.toString('hex')}`;
}

function createDatabase(filename) {
  const raw = new sqlite3.Database(filename);

  const db = {
    run: (sql, params = []) => new Promise((resolve, reject) => {
      raw.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        resolve({ lastID: this.lastID, changes: this.changes });
      });
    }),
    get: (sql, params = []) => new Promise((resolve, reject) => {
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    }),
    all: (sql, params = []) => new Promise((resolve, reject) => {
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    }),
    close: () => new Promise((resolve, reject) =>
      raw.close((err) => (err ? reject(err) : resolve()))
    ),
  };

  db.transaction = async (work) => {
    await db.run('BEGIN');
    try {
      const result = await work();
      await db.run('COMMIT');
      return result;
    } catch (err) {
      await db.run('ROLLBACK');
      throw err;
    }
  };

  return db;
}

async function initDb(db) {
  await db.run('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)');
  await db.run('CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)');
  await db.run('CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)');
  await db.run('CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)');
  await db.run('CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)');

  const leonanHash = await hashPassword('123');
  await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', ['Leonan', 'leonan@fullcycle.com.br', leonanHash]);
  await db.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1)");
  await db.run("INSERT INTO courses (title, price, active) VALUES ('Docker', 497.00, 1)");
  await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
  await db.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
}

module.exports = { createDatabase, initDb, hashPassword };
