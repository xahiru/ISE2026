import 'dart:async';

import 'package:erbs_mobile/app/app_providers.dart';
import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/domain/rental_repository.dart';
import 'package:erbs_mobile/features/rentals/presentation/pages/rental_preview_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

void main() {
  testWidgets(
    'rental starts only after confirmation and blocks duplicate taps',
    (tester) async {
      final repository = _PendingStartRepository();
      final router = GoRouter(
        initialLocation: '/preview',
        routes: [
          GoRoute(
            path: '/preview',
            builder: (context, state) =>
                RentalPreviewPage(preview: _preview, qrCode: 'A' * 43),
          ),
          GoRoute(
            path: '/rentals/active',
            builder: (context, state) =>
                const Scaffold(body: Text('Active rental')),
          ),
        ],
      );
      addTearDown(router.dispose);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [rentalRepositoryProvider.overrideWithValue(repository)],
          child: MaterialApp.router(routerConfig: router),
        ),
      );
      await tester.pumpAndSettle();

      expect(repository.startCalls, 0);
      final startButton = find.widgetWithText(FilledButton, 'Start rental');
      expect(startButton, findsOneWidget);

      await tester.tap(startButton);
      await tester.pump();

      expect(repository.startCalls, 1);
      expect(
        tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
        isNull,
      );

      repository.startCompleter.complete(_startedRental);
      await tester.pumpAndSettle();
      expect(find.text('Active rental'), findsOneWidget);
    },
  );
}

const _preview = RentalPreview(
  bicycleId: 'bike-1',
  bicycleCode: 'EB-1024',
  batteryLevel: 90,
  status: 'AVAILABLE',
  stationName: 'Central Park',
  pricing: RentalPricing(
    unlockFee: 2,
    pricePerMinute: 0.5,
    maximumDailyFee: 80,
  ),
  canStartRental: true,
  reason: null,
);

final _startedRental = Rental(
  id: 'rental-1',
  bicycleId: 'bike-1',
  bicycleCode: 'EB-1024',
  stationName: 'Central Park',
  startTime: DateTime.utc(2026, 12, 8, 5),
  endTime: null,
  durationMinutes: null,
  totalFee: null,
  status: 'ACTIVE',
  payments: const [],
);

class _PendingStartRepository implements RentalRepository {
  final startCompleter = Completer<Rental>();
  var startCalls = 0;

  @override
  Future<RentalPreview> scanBicycle(String qrCode) async =>
      throw UnimplementedError();

  @override
  Future<Rental> startRental(String qrCode) {
    startCalls += 1;
    return startCompleter.future;
  }

  @override
  Future<Rental?> getActiveRental() async => null;

  @override
  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  }) async => throw UnimplementedError();

  @override
  Future<RentalEndResult> endRental(String rentalId) async =>
      throw UnimplementedError();
}
