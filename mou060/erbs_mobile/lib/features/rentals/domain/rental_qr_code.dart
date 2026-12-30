abstract final class RentalQrCode {
  static const _uriPrefix = 'ebrs://bicycle/';
  static final _base64UrlToken = RegExp(r'^[A-Za-z0-9_-]{43}$');
  static final _hexToken = RegExp(r'^[A-Fa-f0-9]{64}$');

  static String? normalize(String? value) {
    final qrCode = value?.trim();
    if (qrCode == null || qrCode.isEmpty || qrCode.length > 256) {
      return null;
    }

    final token = qrCode.startsWith(_uriPrefix)
        ? qrCode.substring(_uriPrefix.length)
        : qrCode;
    if (_base64UrlToken.hasMatch(token) || _hexToken.hasMatch(token)) {
      return qrCode;
    }
    return null;
  }
}
