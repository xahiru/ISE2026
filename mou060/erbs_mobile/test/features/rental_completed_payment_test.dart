import 'package:erbs_mobile/features/payments/domain/payment.dart';
import 'package:erbs_mobile/features/payments/domain/payment_repository.dart';
import 'package:erbs_mobile/features/payments/presentation/payment_providers.dart';
import 'package:erbs_mobile/features/payments/presentation/payment_sheet_presenter.dart';
import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/presentation/pages/rental_completed_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

void main() {
  testWidgets('a submitted sheet remains pending until backend confirms it', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(800, 1000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final repository = _PendingPaymentRepository();
    final presenter = _SubmittedPaymentSheet();
    final router = GoRouter(
      initialLocation: '/summary',
      routes: [
        GoRoute(
          path: '/summary',
          builder: (context, state) => RentalCompletedPage(result: _endResult),
        ),
        GoRoute(
          path: '/home',
          builder: (context, state) => const Scaffold(body: Text('Home')),
        ),
        GoRoute(
          path: '/history',
          builder: (context, state) => const Scaffold(body: Text('History')),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          paymentRepositoryProvider.overrideWithValue(repository),
          paymentSheetPresenterProvider.overrideWithValue(presenter),
        ],
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.pumpAndSettle();

    final payButton = find.widgetWithText(FilledButton, 'Pay ¥9.50');
    await tester.ensureVisible(payButton);
    await tester.tap(payButton);
    await tester.pumpAndSettle();

    expect(presenter.presentCalls, 1);
    expect(repository.intentCalls, 1);
    expect(repository.statusCalls, greaterThanOrEqualTo(2));
    expect(find.text('Pending'), findsOneWidget);
    expect(
      find.text('Payment submitted. EBRS currently reports Pending.'),
      findsOneWidget,
    );
    expect(find.text('Payment confirmed by EBRS.'), findsNothing);
  });
}

final _endResult = RentalEndResult(
  rental: Rental(
    id: 'rental-1',
    bicycleId: 'bike-1',
    bicycleCode: 'EB-1024',
    stationName: 'Central Park',
    startTime: DateTime.utc(2026, 12, 8, 5),
    endTime: DateTime.utc(2026, 12, 8, 5, 15),
    durationMinutes: 15,
    totalFee: 9.5,
    status: 'COMPLETED',
    payments: const [],
  ),
  payment: RentalPayment(
    id: 'payment-1',
    amount: 9.5,
    paymentMethod: 'SIMULATED',
    paymentStatus: 'PENDING',
    paidAt: null,
    createdAt: DateTime.utc(2026, 12, 8, 5, 15),
  ),
);

class _PendingPaymentRepository implements PaymentRepository {
  var intentCalls = 0;
  var statusCalls = 0;

  @override
  Future<PaymentIntentDetails> createPaymentIntent(String rentalId) async {
    intentCalls++;
    return const PaymentIntentDetails(
      paymentId: 'payment-1',
      clientSecret: 'pi_test_secret',
      publishableKey: 'pk_test_example',
      amount: 9.5,
      currency: 'cny',
      status: 'PENDING',
    );
  }

  @override
  Future<Payment> getPaymentStatus(String rentalId) async {
    statusCalls++;
    return Payment(
      id: 'payment-1',
      rentalId: rentalId,
      amount: 9.5,
      currency: 'cny',
      paymentMethod: 'STRIPE',
      paymentStatus: 'PENDING',
      paidAt: null,
      createdAt: DateTime.utc(2026, 12, 8, 5, 15),
      rentalStatus: 'COMPLETED',
      rentalStartTime: DateTime.utc(2026, 12, 8, 5),
      rentalEndTime: DateTime.utc(2026, 12, 8, 5, 15),
      bicycleId: 'bike-1',
      bicycleCode: 'EB-1024',
    );
  }

  @override
  Future<PaymentHistoryResult> getPaymentHistory({
    int page = 1,
    int limit = 20,
    String? paymentStatus,
  }) async => throw UnimplementedError();
}

class _SubmittedPaymentSheet implements PaymentSheetPresenter {
  var presentCalls = 0;

  @override
  Future<PaymentSheetResult> present(PaymentIntentDetails intent) async {
    presentCalls++;
    return const PaymentSheetResult(PaymentSheetStatus.submitted);
  }
}
