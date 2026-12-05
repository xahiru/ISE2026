import { prisma } from "../../config/database.js";

function countBy(rows, field) {
  return Object.fromEntries(
    rows.map((row) => [row[field], row._count._all]),
  );
}

function formatAmount(amount) {
  if (amount === null || amount === undefined) {
    return "0.00";
  }

  const value = String(amount);
  return value.includes(".") ? value : `${value}.00`;
}

export async function getDashboardStats() {
  const [
    totalUsers,
    customers,
    admins,
    totalStations,
    bicycleRows,
    rentalRows,
    paymentRows,
    paidAmount,
  ] = await prisma.$transaction(
    (tx) =>
      Promise.all([
        tx.user.count(),
        tx.user.count({ where: { role: "CUSTOMER" } }),
        tx.user.count({ where: { role: "ADMIN" } }),
        tx.station.count(),
        tx.bicycle.groupBy({
          by: ["status"],
          _count: { _all: true },
        }),
        tx.rental.groupBy({
          by: ["status"],
          _count: { _all: true },
        }),
        tx.payment.groupBy({
          by: ["paymentStatus"],
          _count: { _all: true },
        }),
        tx.payment.aggregate({
          where: { paymentStatus: "PAID" },
          _sum: { amount: true },
        }),
      ]),
    { isolationLevel: "RepeatableRead" },
  );

  const bicyclesByStatus = countBy(bicycleRows, "status");
  const rentalsByStatus = countBy(rentalRows, "status");
  const paymentsByStatus = countBy(paymentRows, "paymentStatus");

  return {
    users: {
      total: totalUsers,
      customers,
      admins,
    },
    stations: {
      total: totalStations,
    },
    bicycles: {
      total: Object.values(bicyclesByStatus).reduce(
        (total, count) => total + count,
        0,
      ),
      available: bicyclesByStatus.AVAILABLE ?? 0,
      rented: bicyclesByStatus.RENTED ?? 0,
      maintenance: bicyclesByStatus.MAINTENANCE ?? 0,
      retired: bicyclesByStatus.RETIRED ?? 0,
    },
    rentals: {
      total: Object.values(rentalsByStatus).reduce(
        (total, count) => total + count,
        0,
      ),
      active: rentalsByStatus.ACTIVE ?? 0,
      completed: rentalsByStatus.COMPLETED ?? 0,
      cancelled: rentalsByStatus.CANCELLED ?? 0,
    },
    payments: {
      total: Object.values(paymentsByStatus).reduce(
        (total, count) => total + count,
        0,
      ),
      pending: paymentsByStatus.PENDING ?? 0,
      paid: paymentsByStatus.PAID ?? 0,
      failed: paymentsByStatus.FAILED ?? 0,
      paidAmount: formatAmount(paidAmount._sum.amount),
    },
  };
}
