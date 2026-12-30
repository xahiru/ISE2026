import 'package:erbs_mobile/app/config/app_config.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('uses an HTTPS API URL with the version prefix by default', () {
    final config = AppConfig();

    expect(config.apiBaseUri.scheme, 'https');
    expect(config.apiBaseUri.path, '/api/v1');
  });

  test('normalizes a trailing slash on the configured API URL', () {
    final config = AppConfig(apiBaseUrl: 'https://api.example.test/api/v1/');

    expect(config.apiBaseUrl, 'https://api.example.test/api/v1');
  });

  test('rejects a URL without the documented API version prefix', () {
    expect(
      () => AppConfig(apiBaseUrl: 'https://api.example.test/api'),
      throwsArgumentError,
    );
  });
}
