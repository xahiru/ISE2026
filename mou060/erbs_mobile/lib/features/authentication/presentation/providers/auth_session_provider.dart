import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/app_providers.dart';
import '../../domain/auth_repository.dart';
import '../../domain/customer_user.dart';

enum AuthSessionStatus { checking, unauthenticated, authenticated }

class AuthSessionState {
  const AuthSessionState({required this.status, this.user});

  final AuthSessionStatus status;
  final CustomerUser? user;
}

final authSessionProvider =
    NotifierProvider<AuthSessionNotifier, AuthSessionState>(
      AuthSessionNotifier.new,
    );

class AuthSessionNotifier extends Notifier<AuthSessionState> {
  @override
  AuthSessionState build() {
    state = const AuthSessionState(status: AuthSessionStatus.checking);
    unawaited(_restoreSession());
    return state;
  }

  Future<void> _restoreSession() async {
    final repository = ref.read(authRepositoryProvider);
    String? token;
    try {
      token = await repository.readSavedToken();
    } catch (_) {
      state = const AuthSessionState(status: AuthSessionStatus.unauthenticated);
      return;
    }
    if (token == null || token.isEmpty) {
      state = const AuthSessionState(status: AuthSessionStatus.unauthenticated);
      return;
    }

    try {
      final user = await repository.getCurrentUser();
      if (!user.isCustomer) {
        await repository.clearSavedToken();
        state = const AuthSessionState(
          status: AuthSessionStatus.unauthenticated,
        );
        return;
      }
      state = AuthSessionState(
        status: AuthSessionStatus.authenticated,
        user: user,
      );
    } catch (_) {
      await repository.clearSavedToken();
      state = const AuthSessionState(status: AuthSessionStatus.unauthenticated);
    }
  }

  Future<void> applyAuthResult(AuthResult result) async {
    state = AuthSessionState(
      status: AuthSessionStatus.authenticated,
      user: result.user,
    );
  }

  Future<void> logout() async {
    await ref.read(authRepositoryProvider).logout();
    state = const AuthSessionState(status: AuthSessionStatus.unauthenticated);
  }

  void markAuthenticated(CustomerUser user) {
    state = AuthSessionState(
      status: AuthSessionStatus.authenticated,
      user: user,
    );
  }

  void markUnauthenticated() {
    state = const AuthSessionState(status: AuthSessionStatus.unauthenticated);
  }
}
