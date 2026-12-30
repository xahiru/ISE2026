import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('registration password accepts exactly 12 characters', () {
    expect(_validRegistrationPassword('a' * 12), isTrue);
  });

  test('registration password rejects fewer than 12 characters', () {
    expect(_validRegistrationPassword('a' * 11), isFalse);
  });

  test('registration password rejects more than 72 UTF-8 bytes', () {
    expect(_validRegistrationPassword('界' * 25), isFalse);
  });
}

bool _validRegistrationPassword(String password) {
  return password.length >= 12 && utf8.encode(password).length <= 72;
}
