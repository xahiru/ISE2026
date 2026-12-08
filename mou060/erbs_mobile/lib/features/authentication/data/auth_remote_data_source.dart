import 'package:dio/dio.dart';

import '../../../core/network/api_exception.dart';
import '../../../core/storage/token_storage.dart';
import '../domain/auth_repository.dart';
import '../domain/customer_user.dart';

class AuthRemoteDataSource implements AuthRepository {
  AuthRemoteDataSource({required this._dio, required this._tokenStorage});

  final Dio _dio;
  final TokenStorage _tokenStorage;

  @override
  Future<AuthResult> login({
    required String email,
    required String password,
  }) async {
    final response = await _post<AuthResult>(
      '/auth/login',
      body: {'email': email.trim().toLowerCase(), 'password': password},
      parser: _parseAuthResult,
    );
    await _tokenStorage.writeToken(response.token);
    return response;
  }

  @override
  Future<AuthResult> register({
    required String name,
    required String email,
    required String password,
  }) async {
    final response = await _post<AuthResult>(
      '/auth/register',
      body: {
        'name': name.trim(),
        'email': email.trim().toLowerCase(),
        'password': password,
      },
      parser: _parseAuthResult,
    );
    await _tokenStorage.writeToken(response.token);
    return response;
  }

  @override
  Future<CustomerUser> getCurrentUser() async {
    try {
      final response = await _dio.get<dynamic>('/auth/me');
      final body = _mapResponse(response.data);
      final data = _mapResponse(body['data']);
      final user = _mapResponse(data['user']);
      return CustomerUser.fromJson(user);
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  @override
  Future<void> logout() async {
    try {
      await _dio.post<dynamic>('/auth/logout');
    } on DioException catch (_) {
      // Logout is stateless. The local token is always deleted below.
    } finally {
      await _tokenStorage.deleteToken();
    }
  }

  @override
  Future<String?> readSavedToken() => _tokenStorage.readToken();

  @override
  Future<void> clearSavedToken() => _tokenStorage.deleteToken();

  Future<T> _post<T>(
    String path, {
    required Map<String, dynamic> body,
    required T Function(Map<String, dynamic>) parser,
  }) async {
    try {
      final response = await _dio.post<dynamic>(path, data: body);
      return parser(_mapResponse(response.data));
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }

  AuthResult _parseAuthResult(Map<String, dynamic> body) {
    final data = _mapResponse(body['data']);
    final user = CustomerUser.fromJson(_mapResponse(data['user']));
    if (!user.isCustomer) {
      throw const ApiException(
        message: 'This application is available to customer accounts only.',
        code: 'CUSTOMER_ACCOUNT_REQUIRED',
      );
    }
    final token = data['token'];
    if (token is! String || token.isEmpty) {
      throw const ApiException(
        message: 'The server response did not include an access token.',
        code: 'INVALID_AUTH_RESPONSE',
      );
    }
    return AuthResult(user: user, token: token);
  }

  Map<String, dynamic> _mapResponse(Object? value) {
    if (value is Map) {
      return value.map((key, item) => MapEntry(key.toString(), item));
    }
    throw const ApiException(
      message: 'The server returned an unexpected authentication response.',
      code: 'INVALID_AUTH_RESPONSE',
    );
  }
}
