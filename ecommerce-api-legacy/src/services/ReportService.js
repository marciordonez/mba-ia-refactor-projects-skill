function createReportService({ paymentModel }) {
  return {
    async getFinancialReport() {
      const rows = await paymentModel.getFinancialReport();

      const coursesMap = new Map();
      for (const row of rows) {
        if (!coursesMap.has(row.course_id)) {
          coursesMap.set(row.course_id, { course: row.title, revenue: 0, students: [] });
        }
        const courseData = coursesMap.get(row.course_id);
        if (row.student !== null) {
          if (row.status === 'PAID') {
            courseData.revenue += row.amount;
          }
          courseData.students.push({
            student: row.student || 'Unknown',
            paid: row.amount || 0,
          });
        }
      }

      return Array.from(coursesMap.values());
    },
  };
}

module.exports = { createReportService };
