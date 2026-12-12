import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:erbs_mobile/core/storage/token_storage.dart';
import 'package:erbs_mobile/features/authentication/data/auth_remote_data_source.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('login stores the returned customer token', () async {
    final storage = _MemoryTokenStorage();
    final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'));
    dio.httpClientAdapter = _AuthAdapter(
      statusCode: 200,
      body: '{"success":true,"data":{"user":{"id":"00000000-0000-4000-8000-000000000001","name":"Test Customer","email":"customer@example.test","role":"CUSTOMER"},"token":"customer-token"}}',
    );
    final repository = AuthRemoteDataSource(dio: dio, tokenStorage: storage);

    final result = await repository.login(
      email: ' CUSTOMER@EXAMPLE.TEST ',
      password: '12characterpw',
    );

    expect(result.user.isCustomer, isTrue);
    expect(result.token, 'customer-token');
    expect(storage.token, 'customer-token');
  });

  test('rejects non-customer login responses', () async {
    final storage = _MemoryTokenStorage();
    final dio = Dio(BaseOptions(baseUrl: 'https://api.example.test'));
    dio.httpClientAdapter = _AuthAdapter(
      statusCode: 200,
      body: '{"success":true,"data":{"user":{"id":"00000000-0000-4000-8000-000000000002","name":"Admin","email":"admin@example.test","role":"ADMIN"},"token":"admin-token"}}',
    );
    final repository = AuthRemoteDataSource(dio: dio, tokenStorage: storage);

    await expectLater(
      repository.login(email: 'admin@example.test', password: '12characterpw'),
      throwsException,
    );
    expect(storage.token, isNull);
  });
}

class _MemoryTokenStorage implements TokenStorage {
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

class _AuthAdapter implements HttpClientAdapter {
  _AuthAdapter({required this.statusCode, required this.body});

  final int statusCode;
  final String body;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    return ResponseBody.fromString(
      body,
      statusCode,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
