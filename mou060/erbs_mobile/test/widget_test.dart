import 'package:erbs_mobile/app/app.dart';
import 'package:erbs_mobile/app/app_providers.dart';
import 'package:erbs_mobile/core/network/api_exception.dart';
import 'package:erbs_mobile/features/authentication/domain/customer_user.dart';
import 'package:erbs_mobile/features/authentication/presentation/providers/auth_session_provider.dart';
import 'package:erbs_mobile/features/bicycles/domain/bicycle.dart';
import 'package:erbs_mobile/features/bicycles/domain/catalog_repository.dart';
import 'package:erbs_mobile/features/profile/domain/customer_profile.dart';
import 'package:erbs_mobile/features/profile/domain/profile_repository.dart';
import 'package:erbs_mobile/features/profile/presentation/providers/profile_providers.dart';
import 'package:erbs_mobile/features/rentals/domain/rental.dart';
import 'package:erbs_mobile/features/rentals/domain/rental_repository.dart';
import 'package:erbs_mobile/features/rentals/presentation/providers/rental_providers.dart';
import 'package:erbs_mobile/features/stations/domain/station.dart';
import 'package:erbs_mobile/shared/models/pagination.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('unauthenticated customers are redirected to sign in', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authSessionProvider.overrideWith(_UnauthenticatedSessionNotifier.new),
        ],
        child: const EbrsApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Sign in'), findsWidgets);
    expect(find.text('Ride your city'), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
  });

  testWidgets('authenticated customers receive only customer tabs', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authSessionProvider.overrideWith(_AuthenticatedSessionNotifier.new),
          catalogRepositoryProvider.overrideWithValue(_FakeCatalogRepository()),
          rentalRepositoryProvider.overrideWithValue(_FakeRentalRepository()),
          profileRepositoryProvider.overrideWithValue(_FakeProfileRepository()),
          activeRentalProvider.overrideWith((ref) async => null),
        ],
        child: const EbrsApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Hello, Test!'), findsOneWidget);
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text('Admin'), findsNothing);

    await tester.tap(find.byIcon(Icons.location_on_outlined));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));

    expect(find.text('Stations'), findsWidgets);

    await tester.tap(find.byIcon(Icons.history).last);
    await tester.pumpAndSettle();
    expect(find.text('My rentals'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.person_outline));
    await tester.pumpAndSettle();
    expect(find.text('Personal information'), findsOneWidget);
    expect(find.text('Test Customer'), findsWidgets);
  });

  testWidgets('home bicycle errors show the backend message and retry', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authSessionProvider.overrideWith(_AuthenticatedSessionNotifier.new),
          catalogRepositoryProvider.overrideWithValue(
            _FailingBicycleCatalogRepository(),
          ),
          rentalRepositoryProvider.overrideWithValue(_FakeRentalRepository()),
          profileRepositoryProvider.overrideWithValue(_FakeProfileRepository()),
          activeRentalProvider.overrideWith((ref) async => null),
        ],
        child: const EbrsApp(),
      ),
    );
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Could not load bicycles.'),
      300,
      scrollable: find.byType(Scrollable).first,
    );

    expect(find.text('Could not load bicycles.'), findsOneWidget);
    expect(
      find.text('HTTP 503: Bicycle catalogue is temporarily unavailable.'),
      findsOneWidget,
    );
    expect(find.widgetWithText(TextButton, 'Retry'), findsOneWidget);
  });
}

class _AuthenticatedSessionNotifier extends AuthSessionNotifier {
  @override
  AuthSessionState build() => const AuthSessionState(
    status: AuthSessionStatus.authenticated,
    user: CustomerUser(
      id: '00000000-0000-4000-8000-000000000001',
      name: 'Test Customer',
      email: 'customer@example.test',
      role: 'CUSTOMER',
    ),
  );
}

class _UnauthenticatedSessionNotifier extends AuthSessionNotifier {
  @override
  AuthSessionState build() =>
      const AuthSessionState(status: AuthSessionStatus.unauthenticated);
}

class _FakeCatalogRepository implements CatalogRepository {
  @override
  Future<BicyclePage> getAvailableBicycles({
    int page = 1,
    int limit = 20,
    String? stationId,
    int? minBattery,
    String? search,
  }) async {
    return const BicyclePage(
      items: [],
      pagination: Pagination(page: 1, limit: 20, total: 0, totalPages: 0),
    );
  }

  @override
  Future<Bicycle> getBicycle(String id) async {
    throw UnimplementedError();
  }

  @override
  Future<StationPage> getStations({
    int page = 1,
    int limit = 20,
    String? name,
  }) async {
    return const StationPage(
      items: [],
      pagination: Pagination(page: 1, limit: 20, total: 0, totalPages: 0),
    );
  }

  @override
  Future<Station> getStation(String id) async {
    throw UnimplementedError();
  }
}

class _FailingBicycleCatalogRepository extends _FakeCatalogRepository {
  @override
  Future<BicyclePage> getAvailableBicycles({
    int page = 1,
    int limit = 20,
    String? stationId,
    int? minBattery,
    String? search,
  }) async {
    throw const ApiException(
      message: 'Bicycle catalogue is temporarily unavailable.',
      statusCode: 503,
    );
  }
}

class _FakeRentalRepository implements RentalRepository {
  @override
  Future<RentalHistoryPage> getRentalHistory({
    int page = 1,
    int limit = 20,
    String? status,
  }) async {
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

class _FakeProfileRepository implements ProfileRepository {
  @override
  Future<CustomerProfile> getProfile() async {
    final registeredAt = DateTime.parse('2026-12-01T10:00:00.000Z');
    return CustomerProfile(
      id: '00000000-0000-4000-8000-000000000001',
      name: 'Test Customer',
      email: 'customer@example.test',
      role: 'CUSTOMER',
      createdAt: registeredAt,
      updatedAt: registeredAt,
    );
  }

  @override
  Future<CustomerProfile> updateName(String name) async =>
      throw UnimplementedError();
}
