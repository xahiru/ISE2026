import '../../../core/network/api_exception.dart';
import 'rental.dart';
import 'rental_repository.dart';

class RentalOutcomeUnconfirmedException implements Exception {
  const RentalOutcomeUnconfirmedException({
    required this.operation,
    required this.mutationError,
    required this.reconciliationError,
  });

  final String operation;
  final ApiException mutationError;
  final ApiException reconciliationError;

  String get message =>
      'Could not confirm the $operation. ${reconciliationError.message}';

  @override
  String toString() =>
      'RentalOutcomeUnconfirmedException($operation): $message';
}

class RentalWorkflow {
  const RentalWorkflow(this._repository);

  final RentalRepository _repository;

  Future<Rental> startRental(String qrCode) async {
    try {
      return await _repository.startRental(qrCode);
    } on ApiException catch (mutationError) {
      if (!_mayHaveCommitted(mutationError)) rethrow;

      try {
        final activeRental = await _repository.getActiveRental();
        if (activeRental != null) return activeRental;
      } on ApiException catch (reconciliationError) {
        throw RentalOutcomeUnconfirmedException(
          operation: 'rental start',
          mutationError: mutationError,
          reconciliationError: reconciliationError,
        );
      }
      rethrow;
    }
  }

  Future<RentalEndResult> endRental(String rentalId) async {
    try {
      return await _repository.endRental(rentalId);
    } on ApiException catch (mutationError) {
      if (!_mayHaveCommitted(mutationError)) rethrow;

      Rental? activeRental;
      try {
        activeRental = await _repository.getActiveRental();
      } on ApiException catch (reconciliationError) {
        throw RentalOutcomeUnconfirmedException(
          operation: 'rental end',
          mutationError: mutationError,
          reconciliationError: reconciliationError,
        );
      }

      try {
        final history = await _repository.getRentalHistory(
          page: 1,
          limit: 20,
          status: 'COMPLETED',
        );
        for (final rental in history.rentals) {
          if (rental.id == rentalId && rental.status == 'COMPLETED') {
            return RentalEndResult(
              rental: rental,
              payment: rental.payments.isEmpty ? null : rental.payments.first,
            );
          }
        }
      } on ApiException catch (reconciliationError) {
        throw RentalOutcomeUnconfirmedException(
          operation: 'rental end',
          mutationError: mutationError,
          reconciliationError: reconciliationError,
        );
      }

      if (activeRental != null) rethrow;
      throw RentalOutcomeUnconfirmedException(
        operation: 'rental end',
        mutationError: mutationError,
        reconciliationError: const ApiException(
          message: 'The completed rental was not found in rental history.',
          code: 'RENTAL_END_NOT_RECONCILED',
        ),
      );
    }
  }

  bool _mayHaveCommitted(ApiException error) {
    final statusCode = error.statusCode;
    return statusCode == null || statusCode >= 500 || statusCode == 409;
  }
}
