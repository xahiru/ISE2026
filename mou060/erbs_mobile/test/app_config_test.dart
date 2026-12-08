import 'package:erbs_mobile/app/config/app_config.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('uses the Android emulator reverse-forward API URL by default', () {
    final config = AppConfig();

    expect(config.apiBaseUrl, 'http://127.0.0.1:5000/api/v1');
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
