import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/app_providers.dart';
import '../../domain/rental.dart';
import '../../domain/rental_workflow.dart';

final rentalWorkflowProvider = Provider<RentalWorkflow>(
  (ref) => RentalWorkflow(ref.watch(rentalRepositoryProvider)),
);

final activeRentalProvider = FutureProvider.autoDispose<Rental?>(
  (ref) => ref.watch(rentalRepositoryProvider).getActiveRental(),
);
