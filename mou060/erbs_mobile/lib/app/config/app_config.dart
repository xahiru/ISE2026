class AppConfig {
  AppConfig({String? apiBaseUrl})
    : apiBaseUrl = _normalize(apiBaseUrl ?? _configuredApiBaseUrl) {
    _validateApiBaseUrl();
  }

  static const _configuredApiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue:
        'https://erbsbackend-production.up.railway.app/api/v1',
  );

  final String apiBaseUrl;

  Uri get apiBaseUri => Uri.parse(apiBaseUrl);

  static String _normalize(String value) =>
      value.trim().replaceFirst(RegExp(r'/+$'), '');

  void _validateApiBaseUrl() {
    final uri = Uri.tryParse(apiBaseUrl);
    if (uri == null ||
        (uri.scheme != 'http' && uri.scheme != 'https') ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        uri.path != '/api/v1') {
      throw ArgumentError.value(
        apiBaseUrl,
        'apiBaseUrl',
        'Expected an HTTP(S) URL ending in /api/v1 without credentials, '
            'query, or fragment.',
      );
    }
  }
}
