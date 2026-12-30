import 'package:erbs_mobile/app/app_providers.dart';
import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/domain/rental_repository.dart';
import 'package:erbs_mobile/features/rentals/presentation/pages/rental_history_detail_page.dart';
import 'package:erbs_mobile/features/rentals/presentation/pages/rental_history_page.dart';
import 'package:erbs_mobile/shared/models/pagination.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('loads backend rental history filters and empty state', (
    tester,
  ) async {
    final repository = _FakeRentalRepository();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [rentalRepositoryProvider.overrideWithValue(repository)],
        child: const MaterialApp(home: RentalHistoryScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No rentals found'), findsOneWidget);
    expect(find.text('All'), findsOneWidget);
    expect(find.text('Active'), findsOneWidget);
    expect(find.text('Completed'), findsOneWidget);
    expect(find.text('Cancelled'), findsOneWidget);
    expect(repository.requestedStatus, isNull);

    await tester.tap(find.text('Completed'));
    await tester.pumpAndSettle();
    expect(repository.requestedStatus, 'COMPLETED');
  });

  testWidgets('shows rental and payment status separately in details', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(home: RentalHistoryDetailPage(rental: _rental())),
    );
    await tester.pumpAndSettle();

    expect(find.text('Rental status'), findsOneWidget);
    expect(find.text('Completed'), findsOneWidget);
    expect(find.text('Payment status'), findsOneWidget);
    expect(find.text('Pending'), findsOneWidget);
    expect(find.text('¥9.50'), findsNWidgets(2));
  });
}

class _FakeRentalRepository implements RentalRepository {
  String? requestedStatus;

  @override
  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  }) async {
    requestedStatus = status;
    return const RentalHistoryPage(
      rentals: [],
      pagination: Pagination(page: 1, limit: 20, total: 0, totalPages: 0),
    );
  }

  @override
  Future<Rental> startRental(String qrCode) async => throw UnimplementedError();

  @override
  Future<Rental?> getActiveRental() async => throw UnimplementedError();

  @override
  Future<RentalPreview> scanBicycle(String qrCode) async =>
      throw UnimplementedError();

  @override
  Future<RentalEndResult> endRental(String rentalId) async =>
      throw UnimplementedError();
}

Rental _rental() {
  final start = DateTime.parse('2026-12-06T08:00:00.000Z');
  return Rental(
    id: 'rental-1',
    bicycleId: 'bicycle-1',
    bicycleCode: 'EB-1024',
    stationName: 'Central station',
    startTime: start,
    endTime: start.add(const Duration(minutes: 14)),
    durationMinutes: 14,
    totalFee: 9.5,
    status: 'COMPLETED',
    payments: [
      RentalPayment(
        id: 'payment-1',
        amount: 9.5,
        paymentMethod: 'STRIPE',
        paymentStatus: 'PENDING',
        paidAt: null,
        createdAt: start.add(const Duration(minutes: 14)),
      ),
    ],
  );
}
