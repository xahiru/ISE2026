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
    userRows,
    totalStations,
    bicycleRows,
    rentalRows,
    paymentRows,
  ] = await prisma.$transaction(
    (tx) =>
      Promise.all([
        tx.user.groupBy({
          by: ["role"],
          _count: { _all: true },
        }),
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
          _sum: { amount: true },
        }),
      ]),
    { isolationLevel: "RepeatableRead", timeout: 15_000 },
  );

  const usersByRole = countBy(userRows, "role");
  const bicyclesByStatus = countBy(bicycleRows, "status");
  const rentalsByStatus = countBy(rentalRows, "status");
  const paymentsByStatus = countBy(paymentRows, "paymentStatus");
  const paymentGroupsByStatus = Object.fromEntries(
    paymentRows.map((row) => [row.paymentStatus, row]),
  );

  return {
    users: {
      total: Object.values(usersByRole).reduce(
        (total, count) => total + count,
        0,
      ),
      customers: usersByRole.CUSTOMER ?? 0,
      admins: usersByRole.ADMIN ?? 0,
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
      paidAmount: formatAmount(paymentGroupsByStatus.PAID?._sum.amount),
    },
  };
}
