import { successResponse } from "../../utils/ApiResponse.js";
import {
  getCustomerPaymentHistory,
  listAdminPayments,
  payForRental,
} from "./payments.service.js";

export async function payRental(req, res) {
  const payment = await payForRental(
    req.validated.params.rentalId,
    req.user.id,
    req.validated.body.simulateFailure,
  );
  return successResponse(res, 200, "Payment attempt processed", { payment });
}

export async function getPaymentHistory(req, res) {
  const result = await getCustomerPaymentHistory(
    req.user.id,
    req.validated.query,
  );
  return successResponse(res, 200, "Payment history", result);
}

export async function getAdminPaymentHistory(req, res) {
  const result = await listAdminPayments(req.validated.query);
  return successResponse(res, 200, "Payments", result);
}
