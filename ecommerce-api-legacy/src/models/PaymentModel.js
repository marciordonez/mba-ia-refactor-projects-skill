function createPaymentModel(db) {
  return {
    create: (enrollmentId, amount, status) =>
      db.run(
        'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrollmentId, amount, status]
      ),

    deleteByEnrollmentIds: async (enrollmentIds) => {
      if (enrollmentIds.length === 0) return;
      const placeholders = enrollmentIds.map(() => '?').join(',');
      await db.run(
        `DELETE FROM payments WHERE enrollment_id IN (${placeholders})`,
        enrollmentIds
      );
    },

    getFinancialReport: () =>
      db.all(`
        SELECT c.id AS course_id, c.title, u.name AS student, p.amount, p.status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN users u ON u.id = e.user_id
        LEFT JOIN payments p ON p.enrollment_id = e.id
        ORDER BY c.id
      `),
  };
}

module.exports = { createPaymentModel };
