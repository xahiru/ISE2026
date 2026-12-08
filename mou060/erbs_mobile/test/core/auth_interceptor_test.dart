import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/core/network/auth_interceptor.dart';
import 'package:erbs_mobile/core/storage/token_storage.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('adds a bearer token when one is stored', () async {
    final adapter = _TestAdapter(statusCode: 200);
    final dio = _createDio(
      adapter: adapter,
      tokenStorage: _MemoryTokenStorage('customer-token'),
    );

    await dio.get<void>('/api/v1/users/me');

    expect(adapter.authorizationHeader, 'Bearer customer-token');
    dio.close(force: true);
  });

  test('clears the session after a 401 and propagates the response', () async {
    final adapter = _TestAdapter(statusCode: 401);
    final storage = _MemoryTokenStorage('expired-token');
    var unauthorizedCount = 0;
    var sessionAuthenticated = true;
    final dio = _createDio(
      adapter: adapter,
      tokenStorage: storage,
      onUnauthorized: () async {
        unauthorizedCount++;
        try {
          await storage.deleteToken();
        } finally {
          sessionAuthenticated = false;
        }
      },
    );

    await expectLater(
      dio.get<void>('/api/v1/users/me'),
      throwsA(isA<DioException>()),
    );

    expect(unauthorizedCount, 1);
    expect(storage.token, isNull);
    expect(sessionAuthenticated, isFalse);
    dio.close(force: true);
  });
}

Dio _createDio({
  required _TestAdapter adapter,
  required TokenStorage tokenStorage,
  Future<void> Function()? onUnauthorized,
}) {
  final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'));
  dio.httpClientAdapter = adapter;
  dio.interceptors.add(
    AuthInterceptor(tokenStorage, onUnauthorized ?? () async {}),
  );
  return dio;
}

class _MemoryTokenStorage implements TokenStorage {
  _MemoryTokenStorage(this.token);

  String? token;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeToken(String token) async {
    this.token = token;
  }

  @override
  Future<void> deleteToken() async {
    token = null;
  }
}

class _TestAdapter implements HttpClientAdapter {
  _TestAdapter({required this.statusCode});

  final int statusCode;
  String? authorizationHeader;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    authorizationHeader = options.headers['Authorization'] as String?;
    return ResponseBody.fromString(
      statusCode == 401
          ? '{"success":false,"message":"Unauthenticated"}'
          : '{"success":true}',
      statusCode,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
