import 'package:dio/dio.dart';

import '../../app/config/app_config.dart';
import '../storage/token_storage.dart';
import 'auth_interceptor.dart';

class ApiClient {
  ApiClient({
    required AppConfig config,
    required TokenStorage tokenStorage,
    required Future<void> Function() onUnauthorized,
  }) : dio = Dio(
         BaseOptions(
           baseUrl: config.apiBaseUrl,
           connectTimeout: const Duration(seconds: 15),
           receiveTimeout: const Duration(seconds: 30),
           sendTimeout: const Duration(seconds: 15),
           contentType: Headers.jsonContentType,
           headers: const {Headers.acceptHeader: Headers.jsonContentType},
         ),
       ) {
    dio.interceptors.add(AuthInterceptor(tokenStorage, onUnauthorized));
  }

  final Dio dio;

  void close() => dio.close(force: true);
}
