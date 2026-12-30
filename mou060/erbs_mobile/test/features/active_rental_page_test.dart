import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/presentation/pages/active_rental_page.dart';
import 'package:erbs_mobile/features/rentals/presentation/providers/rental_providers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('refreshes active rental state when the app resumes', (
    tester,
  ) async {
    var activeRentalRequests = 0;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          activeRentalProvider.overrideWith((ref) async {
            activeRentalRequests += 1;
            return _activeRental;
          }),
        ],
        child: const MaterialApp(home: ActiveRentalPage()),
      ),
    );
    await tester.pump();
    expect(activeRentalRequests, 1);

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    await tester.pump();

    expect(activeRentalRequests, 2);
    expect(find.text('EB-1024'), findsOneWidget);

    await tester.pumpWidget(const SizedBox.shrink());
  });
}

final _activeRental = Rental(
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
