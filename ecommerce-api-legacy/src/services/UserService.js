function createUserService({ db, enrollmentModel, paymentModel, userModel }) {
  return {
    async deleteUser(userId) {
      return db.transaction(async () => {
        const enrollmentIds = await enrollmentModel.getIdsByUserId(userId);
        await paymentModel.deleteByEnrollmentIds(enrollmentIds);
        await enrollmentModel.deleteByUserId(userId);
        await userModel.deleteById(userId);
      });
    },
  };
}

module.exports = { createUserService };
