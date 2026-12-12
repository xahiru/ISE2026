import 'customer_user.dart';

abstract interface class AuthRepository {
  Future<AuthResult> login({required String email, required String password});

  Future<AuthResult> register({
    required String name,
    required String email,
    required String password,
  });

  Future<CustomerUser> getCurrentUser();

  Future<void> logout();

  Future<String?> readSavedToken();

  Future<void> clearSavedToken();
}

class AuthResult {
  const AuthResult({required this.user, required this.token});

  final CustomerUser user;
  final String token;
}
