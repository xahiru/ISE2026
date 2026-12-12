import 'rental.dart';

abstract interface class RentalRepository {
  Future<RentalPreview> scanBicycle(String qrCode);

  Future<Rental> startRental(String qrCode);

  Future<Rental?> getActiveRental();

  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  });

  Future<RentalEndResult> endRental(String rentalId);
}
