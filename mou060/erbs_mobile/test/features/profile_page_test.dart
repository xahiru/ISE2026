import 'package:erbs_mobile/features/authentication/domain/customer_user.dart';
import 'package:erbs_mobile/features/authentication/presentation/providers/auth_session_provider.dart';
import 'package:erbs_mobile/features/profile/domain/customer_profile.dart';
import 'package:erbs_mobile/features/profile/domain/profile_repository.dart';
import 'package:erbs_mobile/features/profile/presentation/pages/profile_page.dart';
import 'package:erbs_mobile/features/profile/presentation/providers/profile_providers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('loads profile and saves a validated name through the API', (
    tester,
  ) async {
    final repository = _FakeProfileRepository();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          profileRepositoryProvider.overrideWithValue(repository),
          authSessionProvider.overrideWith(_TestAuthSessionNotifier.new),
        ],
        child: const MaterialApp(home: ProfilePage()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Test Customer'), findsWidgets);
    expect(find.text('customer@example.test'), findsWidgets);

    await tester.tap(find.text('Edit'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), 'Updated Customer');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(repository.updatedName, 'Updated Customer');
    expect(find.text('Name updated'), findsOneWidget);
  });
}

class _FakeProfileRepository implements ProfileRepository {
  String? updatedName;

  @override
  Future<CustomerProfile> getProfile() async => _profile();

  @override
  Future<CustomerProfile> updateName(String name) async {
    updatedName = name;
    return _profile(name: name);
  }
}

class _TestAuthSessionNotifier extends AuthSessionNotifier {
  @override
  AuthSessionState build() => const AuthSessionState(
    status: AuthSessionStatus.authenticated,
    user: CustomerUser(
      id: 'customer-1',
      name: 'Test Customer',
      email: 'customer@example.test',
      role: 'CUSTOMER',
    ),
  );
}

CustomerProfile _profile({String name = 'Test Customer'}) {
  final registeredAt = DateTime.parse('2026-12-01T10:00:00.000Z');
  return CustomerProfile(
    id: 'customer-1',
    name: name,
    email: 'customer@example.test',
    role: 'CUSTOMER',
    createdAt: registeredAt,
    updatedAt: registeredAt,
  );
}
