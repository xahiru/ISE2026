import '../../../shared/models/pagination.dart';

class RentalPricing {
  const RentalPricing({
    required this.unlockFee,
    required this.pricePerMinute,
    required this.maximumDailyFee,
  });

  final double unlockFee;
  final double pricePerMinute;
  final double? maximumDailyFee;

  factory RentalPricing.fromJson(Map<String, dynamic> json) {
    return RentalPricing(
      unlockFee: (json['unlockFee'] as num).toDouble(),
      pricePerMinute: (json['pricePerMinute'] as num).toDouble(),
      maximumDailyFee: (json['maximumDailyFee'] as num?)?.toDouble(),
    );
  }
}

class RentalPreview {
  const RentalPreview({
    required this.bicycleId,
    required this.bicycleCode,
    required this.batteryLevel,
    required this.status,
    required this.stationName,
    required this.pricing,
    required this.canStartRental,
    required this.reason,
  });

  final String bicycleId;
  final String bicycleCode;
  final int batteryLevel;
  final String status;
  final String? stationName;
  final RentalPricing? pricing;
  final bool canStartRental;
  final String? reason;

  factory RentalPreview.fromJson(Map<String, dynamic> json) {
    final station = json['station'];
    final pricing = json['pricing'];
    return RentalPreview(
      bicycleId: json['bicycleId'] as String,
      bicycleCode: json['bicycleCode'] as String,
      batteryLevel: json['batteryLevel'] as int,
      status: json['status'] as String,
      stationName: station is Map
          ? Map<String, dynamic>.from(station)['name'] as String?
          : null,
      pricing: pricing is Map
          ? RentalPricing.fromJson(Map<String, dynamic>.from(pricing))
          : null,
      canStartRental: json['canStartRental'] as bool,
      reason: json['reason'] as String?,
    );
  }
}

class RentalPayment {
  const RentalPayment({
    required this.id,
    required this.amount,
    required this.paymentMethod,
    required this.paymentStatus,
    required this.paidAt,
    required this.createdAt,
  });

  final String id;
  final double amount;
  final String paymentMethod;
  final String paymentStatus;
  final DateTime? paidAt;
  final DateTime createdAt;

  factory RentalPayment.fromJson(Map<String, dynamic> json) {
    return RentalPayment(
      id: json['id'] as String,
      amount: (json['amount'] as num).toDouble(),
      paymentMethod: json['paymentMethod'] as String,
      paymentStatus: json['paymentStatus'] as String,
      paidAt: (json['paidAt'] as String?) == null
          ? null
          : DateTime.parse(json['paidAt'] as String),
      createdAt: DateTime.parse(json['createdAt'] as String),
    );
  }
}

class Rental {
  const Rental({
    required this.id,
    required this.bicycleId,
    required this.bicycleCode,
    required this.stationName,
    required this.startTime,
    required this.endTime,
    required this.durationMinutes,
    required this.totalFee,
    required this.status,
    required this.payments,
  });

  final String id;
  final String bicycleId;
  final String bicycleCode;
  final String? stationName;
  final DateTime startTime;
  final DateTime? endTime;
  final int? durationMinutes;
  final double? totalFee;
  final String status;
  final List<RentalPayment> payments;

  factory Rental.fromJson(Map<String, dynamic> json) {
    final bicycle = Map<String, dynamic>.from(json['bicycle'] as Map);
    final station = bicycle['station'];
    final rawPayments = json['payments'];
    return Rental(
      id: json['id'] as String,
      bicycleId: bicycle['id'] as String,
      bicycleCode: bicycle['bicycleCode'] as String,
      stationName: station is Map
          ? Map<String, dynamic>.from(station)['name'] as String?
          : null,
      startTime: DateTime.parse(json['startTime'] as String),
      endTime: (json['endTime'] as String?) == null
          ? null
          : DateTime.parse(json['endTime'] as String),
      durationMinutes: json['durationMinutes'] as int?,
      totalFee: (json['totalFee'] as num?)?.toDouble(),
      status: json['status'] as String,
      payments: rawPayments is List
          ? rawPayments
                .map(
                  (payment) => RentalPayment.fromJson(
                    Map<String, dynamic>.from(payment as Map),
                  ),
                )
                .toList(growable: false)
          : const [],
    );
  }
}

class RentalEndResult {
  const RentalEndResult({required this.rental, required this.payment});

  final Rental rental;
  final RentalPayment? payment;
}

class RentalHistoryPage {
  const RentalHistoryPage({required this.rentals, required this.pagination});

  final List<Rental> rentals;
  final Pagination pagination;
}
