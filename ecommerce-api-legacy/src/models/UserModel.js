function createUserModel(db) {
  return {
    findByEmail: (email) =>
      db.get('SELECT id, name, email FROM users WHERE email = ?', [email]),

    create: async (name, email, hashedPassword) => {
      const { lastID } = await db.run(
        'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, hashedPassword]
      );
      return lastID;
    },

    deleteById: (id) =>
      db.run('DELETE FROM users WHERE id = ?', [id]),
  };
}

module.exports = { createUserModel };
