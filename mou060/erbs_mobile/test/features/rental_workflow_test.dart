import 'package:erbs_mobile/core/network/api_exception.dart';
import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/domain/rental_repository.dart';
import 'package:erbs_mobile/features/rentals/domain/rental_workflow.dart';
import 'package:erbs_mobile/shared/models/pagination.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'reconciles an uncertain rental start using backend active state',
    () async {
      final activeRental = _rental(id: 'rental-1', status: 'ACTIVE');
      final repository = _FakeRentalRepository(
        startError: const ApiException(message: 'Connection lost'),
        activeRental: activeRental,
      );

      final rental = await RentalWorkflow(repository).startRental('qr-token');

      expect(rental.id, activeRental.id);
      expect(repository.startCalls, 1);
      expect(repository.activeCalls, 1);
    },
  );

  test('reconciles an uncertain end from backend rental history', () async {
    final completed = _rental(
      id: 'rental-1',
      status: 'COMPLETED',
      totalFee: 9.5,
      payments: [
        RentalPayment(
          id: 'payment-1',
          amount: 9.5,
          paymentMethod: 'SIMULATED',
          paymentStatus: 'PENDING',
          paidAt: null,
          createdAt: DateTime.utc(2026, 12, 8, 5, 15),
        ),
      ],
    );
    final repository = _FakeRentalRepository(
      endError: const ApiException(message: 'Connection lost'),
      history: RentalHistoryPage(
        rentals: [completed],
        pagination: const Pagination(
          page: 1,
          limit: 20,
          total: 1,
          totalPages: 1,
        ),
      ),
    );

    final result = await RentalWorkflow(repository).endRental('rental-1');

    expect(result.rental.totalFee, 9.5);
    expect(result.payment?.paymentStatus, 'PENDING');
    expect(repository.activeCalls, 1);
    expect(repository.historyCalls, 1);
  });

  test(
    'finds an ended rental even if another active rental now exists',
    () async {
      final completed = _rental(
        id: 'rental-ended',
        status: 'COMPLETED',
        totalFee: 9.5,
      );
      final repository = _FakeRentalRepository(
        endError: const ApiException(message: 'Connection lost'),
        activeRental: _rental(id: 'rental-new', status: 'ACTIVE'),
        history: RentalHistoryPage(
          rentals: [completed],
          pagination: const Pagination(
            page: 1,
            limit: 20,
            total: 1,
            totalPages: 1,
          ),
        ),
      );

      final result = await RentalWorkflow(repository).endRental('rental-ended');

      expect(result.rental.id, 'rental-ended');
      expect(result.rental.totalFee, 9.5);
    },
  );

  test('does not reconcile a definite client error', () async {
    final repository = _FakeRentalRepository(
      startError: const ApiException(
        message: 'Invalid QR code',
        statusCode: 400,
      ),
    );

    await expectLater(
      RentalWorkflow(repository).startRental('bad-code'),
      throwsA(isA<ApiException>()),
    );

    expect(repository.activeCalls, 0);
  });
}

Rental _rental({
  required String id,
  required String status,
  double? totalFee,
  List<RentalPayment> payments = const [],
}) {
  return Rental(
    id: id,
    bicycleId: 'bike-1',
    bicycleCode: 'EB-1024',
    stationName: 'Central Park',
    startTime: DateTime.utc(2026, 12, 8, 5),
    endTime: status == 'COMPLETED' ? DateTime.utc(2026, 12, 8, 5, 15) : null,
    durationMinutes: status == 'COMPLETED' ? 15 : null,
    totalFee: totalFee,
    status: status,
    payments: payments,
  );
}

class _FakeRentalRepository implements RentalRepository {
  _FakeRentalRepository({
    this.startError,
    this.endError,
    this.activeRental,
    this.history,
  });

  final ApiException? startError;
  final ApiException? endError;
  final Rental? activeRental;
  final RentalHistoryPage? history;
  var startCalls = 0;
  var activeCalls = 0;
  var historyCalls = 0;

  @override
  Future<RentalPreview> scanBicycle(String qrCode) async =>
      throw UnimplementedError();

  @override
  Future<Rental> startRental(String qrCode) async {
    startCalls += 1;
    if (startError != null) throw startError!;
    return _rental(id: 'rental-started', status: 'ACTIVE');
  }

  @override
  Future<Rental?> getActiveRental() async {
    activeCalls += 1;
    return activeRental;
  }

  @override
  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  }) async {
    historyCalls += 1;
    return history!;
  }

  @override
  Future<RentalEndResult> endRental(String rentalId) async {
    if (endError != null) throw endError!;
    throw UnimplementedError();
  }
}
