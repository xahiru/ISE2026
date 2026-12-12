import 'package:erbs_mobile/features/rentals/domain/rental_qr_code.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('RentalQrCode', () {
    test('accepts backend-supported raw token formats', () {
      expect(RentalQrCode.normalize('A' * 43), 'A' * 43);
      expect(RentalQrCode.normalize('a' * 64), 'a' * 64);
    });

    test('accepts the backend bicycle URI format', () {
      const code = 'ebrs://bicycle/';
      expect(RentalQrCode.normalize('$code${'A' * 43}'), '$code${'A' * 43}');
      expect(RentalQrCode.normalize('$code${'a' * 64}'), '$code${'a' * 64}');
    });

    test('trims surrounding whitespace but rejects unsupported formats', () {
      final token = 'A' * 43;
      expect(RentalQrCode.normalize('  $token \n'), token);
      expect(RentalQrCode.normalize('https://example.test/$token'), isNull);
      expect(RentalQrCode.normalize('A' * 42), isNull);
      expect(RentalQrCode.normalize('ebrs://bicycle/$token/extra'), isNull);
      expect(RentalQrCode.normalize(''), isNull);
      expect(RentalQrCode.normalize(null), isNull);
    });
  });
}
