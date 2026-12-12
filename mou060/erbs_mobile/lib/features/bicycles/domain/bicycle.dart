class Bicycle {
  const Bicycle({
    required this.id,
    required this.bicycleCode,
    required this.bicycleType,
    required this.batteryLevel,
    required this.status,
    required this.stationId,
    required this.station,
    required this.createdAt,
    required this.updatedAt,
  });

  final String id;
  final String bicycleCode;
  final String bicycleType;
  final int batteryLevel;
  final String status;
  final String stationId;
  final BicycleStation? station;
  final String createdAt;
  final String updatedAt;

  factory Bicycle.fromJson(Map<String, dynamic> json) {
    return Bicycle(
      id: json['id'] as String,
      bicycleCode: json['bicycleCode'] as String,
      bicycleType: json['bicycleType'] as String,
      batteryLevel: json['batteryLevel'] as int,
      status: json['status'] as String,
      stationId: json['stationId'] as String,
      station: json['station'] is Map
          ? BicycleStation.fromJson(
              Map<String, dynamic>.from(json['station'] as Map),
            )
          : null,
      createdAt: json['createdAt'] as String,
      updatedAt: json['updatedAt'] as String,
    );
  }
}

class BicycleStation {
  const BicycleStation({required this.id, required this.name});

  final String id;
  final String name;

  factory BicycleStation.fromJson(Map<String, dynamic> json) {
    return BicycleStation(
      id: json['id'] as String,
      name: json['name'] as String,
    );
  }
}
