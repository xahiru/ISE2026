import 'package:erbs_mobile/features/payments/domain/payment.dart';
import 'package:erbs_mobile/features/payments/domain/payment_repository.dart';
import 'package:erbs_mobile/features/payments/presentation/payment_history_page.dart';
import 'package:erbs_mobile/features/payments/presentation/payment_providers.dart';
import 'package:erbs_mobile/shared/models/pagination.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows an honest empty state and documented payment filters', (
    tester,
  ) async {
    final repository = _EmptyPaymentRepository();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [paymentRepositoryProvider.overrideWithValue(repository)],
        child: const MaterialApp(home: PaymentHistoryPage()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No payments found'), findsOneWidget);
    expect(find.text('All'), findsOneWidget);
    expect(find.text('Paid'), findsOneWidget);
    expect(find.text('Pending'), findsOneWidget);
    expect(find.text('Failed'), findsOneWidget);
    expect(find.text('Cancelled'), findsOneWidget);
    expect(repository.requestedStatus, isNull);
  });
}

class _EmptyPaymentRepository implements PaymentRepository {
  String? requestedStatus;

  @override
  Future<PaymentIntentDetails> createPaymentIntent(String rentalId) async =>
      throw UnimplementedError();

  @override
  Future<Payment> getPaymentStatus(String rentalId) async =>
      throw UnimplementedError();

  @override
  Future<PaymentHistoryResult> getPaymentHistory({
    int page = 1,
    int limit = 20,
    String? paymentStatus,
  }) async {
    requestedStatus = paymentStatus;
    return const PaymentHistoryResult(
      payments: [],
      pagination: Pagination(page: 1, limit: 20, total: 0, totalPages: 0),
    );
  }
}
