function createEnrollmentModel(db) {
  return {
    create: (userId, courseId) =>
      db.run(
        'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
        [userId, courseId]
      ),

    getIdsByUserId: async (userId) => {
      const rows = await db.all('SELECT id FROM enrollments WHERE user_id = ?', [userId]);
      return rows.map((r) => r.id);
    },

    deleteByUserId: (userId) =>
      db.run('DELETE FROM enrollments WHERE user_id = ?', [userId]),
  };
}

module.exports = { createEnrollmentModel };
