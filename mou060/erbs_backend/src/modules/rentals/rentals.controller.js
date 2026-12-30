import { successResponse } from "../../utils/ApiResponse.js";
import {
  endRental,
  getActiveRental,
  getAdminRental,
  getRentalHistory,
  listAdminRentals,
  scanBicycle,
  startRental,
} from "./rentals.service.js";

export async function scanQrCode(req, res) {
  const preview = await scanBicycle(
    req.validated.body.qrCode,
    req.user.id,
  );
  return successResponse(res, 200, "Bicycle preview", preview);
}

export async function startRentalForCustomer(req, res) {
  const rental = await startRental(
    req.validated.body.qrCode,
    req.user.id,
  );
  return successResponse(res, 201, "Rental started successfully", { rental });
}

export async function getCustomerActiveRental(req, res) {
  const rental = await getActiveRental(req.user.id);
  return successResponse(res, 200, "Active rental", { rental });
}

export async function getCustomerRentalHistory(req, res) {
  const result = await getRentalHistory(
    req.user.id,
    req.validated.query,
  );
  return successResponse(res, 200, "Rental history", result);
}

export async function endCustomerRental(req, res) {
  const result = await endRental(
    req.validated.params.id,
    req.user.id,
  );
  return successResponse(res, 200, "Rental completed", result);
}

export async function getAdminRentals(req, res) {
  const result = await listAdminRentals(req.validated.query);
  return successResponse(res, 200, "Rentals", result);
}

export async function getAdminRentalById(req, res) {
  const rental = await getAdminRental(req.validated.params.id);
  return successResponse(res, 200, "Rental details", { rental });
}
