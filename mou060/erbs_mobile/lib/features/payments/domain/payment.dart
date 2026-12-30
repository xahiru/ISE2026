import '../../../shared/models/pagination.dart';

class PaymentIntentDetails {
  const PaymentIntentDetails({
    required this.paymentId,
    required this.clientSecret,
    required this.publishableKey,
    required this.amount,
    required this.currency,
    required this.status,
  });

  final String paymentId;
  final String clientSecret;
  final String publishableKey;
  final double amount;
  final String currency;
  final String status;

  factory PaymentIntentDetails.fromJson(Map<String, dynamic> json) {
    return PaymentIntentDetails(
      paymentId: json['paymentId'] as String,
      clientSecret: json['clientSecret'] as String,
      publishableKey: json['publishableKey'] as String,
      amount: (json['amount'] as num).toDouble(),
      currency: json['currency'] as String,
      status: json['status'] as String,
    );
  }
}

class Payment {
  const Payment({
    required this.id,
    required this.rentalId,
    required this.amount,
    required this.currency,
    required this.paymentMethod,
    required this.paymentStatus,
    required this.paidAt,
    required this.createdAt,
    required this.rentalStatus,
    required this.rentalStartTime,
    required this.rentalEndTime,
    required this.bicycleId,
    required this.bicycleCode,
  });

  final String id;
  final String rentalId;
  final double amount;
  final String currency;
  final String paymentMethod;
  final String paymentStatus;
  final DateTime? paidAt;
  final DateTime createdAt;
  final String? rentalStatus;
  final DateTime? rentalStartTime;
  final DateTime? rentalEndTime;
  final String? bicycleId;
  final String? bicycleCode;

  factory Payment.fromJson(Map<String, dynamic> json) {
    final rental = _asMap(json['rental']);
    final bicycle = _asMap(rental?['bicycle']);
    return Payment(
      id: (json['id'] ?? json['paymentId']) as String,
      rentalId: json['rentalId'] as String,
      amount: (json['amount'] as num).toDouble(),
      currency: json['currency'] as String,
      paymentMethod: json['paymentMethod'] as String,
      paymentStatus: json['paymentStatus'] as String,
      paidAt: _dateTime(json['paidAt']),
      createdAt: DateTime.parse(json['createdAt'] as String),
      rentalStatus: rental?['status'] as String?,
      rentalStartTime: _dateTime(rental?['startTime']),
      rentalEndTime: _dateTime(rental?['endTime']),
      bicycleId: bicycle?['id'] as String?,
      bicycleCode: bicycle?['bicycleCode'] as String?,
    );
  }
}

class PaymentHistoryResult {
  const PaymentHistoryResult({
    required this.payments,
    required this.pagination,
  });

  final List<Payment> payments;
  final Pagination pagination;
}

Map<String, dynamic>? _asMap(Object? value) {
  if (value is Map) {
    return value.map((key, item) => MapEntry(key.toString(), item));
  }
  return null;
}

DateTime? _dateTime(Object? value) {
  if (value == null) return null;
  return DateTime.parse(value as String);
}
