import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../../../core/widgets/ebrs_primary_button.dart';
import '../../domain/rental.dart';
import '../../domain/rental_workflow.dart';
import '../providers/rental_providers.dart';

class ActiveRentalPage extends ConsumerStatefulWidget {
  const ActiveRentalPage({this.initialRental, super.key});

  final Rental? initialRental;

  @override
  ConsumerState<ActiveRentalPage> createState() => _ActiveRentalPageState();
}

class _ActiveRentalPageState extends ConsumerState<ActiveRentalPage>
    with WidgetsBindingObserver {
  Timer? _timer;
  var _isEnding = false;
  String? _actionError;
  String? _refreshError;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      ref.invalidate(activeRentalProvider);
    }
  }

  @override
  Widget build(BuildContext context) {
    final activeRental = ref.watch(activeRentalProvider);
    final rental = activeRental.when<Rental?>(
      data: (value) => value,
      loading: () => widget.initialRental,
      error: (error, stackTrace) => widget.initialRental,
    );

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Back to Home',
          onPressed: () => context.go(AppRoutes.home),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Active rental'),
        actions: [
          if (rental != null) const _ActiveStatusChip(),
          const SizedBox(width: EbrsSpacing.md),
        ],
      ),
      body: SafeArea(
        child: rental == null
            ? _emptyOrLoading(context, activeRental)
            : _activeRentalContent(context, rental, activeRental),
      ),
    );
  }

  Widget _emptyOrLoading(
    BuildContext context,
    AsyncValue<Rental?> activeRental,
  ) {
    if (activeRental.isLoading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (activeRental.hasError) {
      return _StatusPanel(
        icon: Icons.cloud_off_outlined,
        message: 'Could not load your active rental.',
        detail: _errorMessage(activeRental.error),
        actionLabel: 'Retry',
        onPressed: () => ref.invalidate(activeRentalProvider),
      );
    }
    return _StatusPanel(
      icon: Icons.pedal_bike_outlined,
      message: 'You do not have an active rental.',
      detail: 'Start a ride by scanning a bicycle QR code.',
      actionLabel: 'Back to Home',
      onPressed: () => context.go(AppRoutes.home),
    );
  }

  Widget _activeRentalContent(
    BuildContext context,
    Rental rental,
    AsyncValue<Rental?> activeRental,
  ) {
    final elapsed = DateTime.now().difference(rental.startTime);
    final safeElapsed = elapsed.isNegative ? Duration.zero : elapsed;
    return ListView(
      padding: const EdgeInsets.fromLTRB(
        EbrsSpacing.page,
        EbrsSpacing.md,
        EbrsSpacing.page,
        EbrsSpacing.xl,
      ),
      children: [
        if (activeRental.hasError && widget.initialRental != null)
          _MessageBanner(
            message:
                'Showing the confirmed rental details, but the latest status '
                'could not be refreshed: ${_errorMessage(activeRental.error)}',
          ),
        if (_refreshError != null) _MessageBanner(message: _refreshError!),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(EbrsSpacing.xl),
            child: Column(
              children: [
                Container(
                  width: 76,
                  height: 76,
                  decoration: const BoxDecoration(
                    shape: BoxShape.circle,
                    color: EbrsColors.softPink,
                  ),
                  child: const Icon(
                    Icons.pedal_bike,
                    size: 40,
                    color: EbrsColors.primaryPink,
                  ),
                ),
                const SizedBox(height: EbrsSpacing.lg),
                Text(
                  _formatElapsed(safeElapsed),
                  style: Theme.of(context).textTheme.displayLarge?.copyWith(
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                ),
                const SizedBox(height: EbrsSpacing.xs),
                Text(
                  'Elapsed time · estimate',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: EbrsSpacing.md),
                Text(
                  'The backend calculates the final duration and fee when '
                  'you end this rental.',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: EbrsSpacing.md),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(EbrsSpacing.lg),
            child: Row(
              children: [
                Container(
                  width: 64,
                  height: 56,
                  decoration: BoxDecoration(
                    color: EbrsColors.cardBackground,
                    borderRadius: BorderRadius.circular(EbrsRadius.small),
                  ),
                  child: const Icon(
                    Icons.electric_bike,
                    color: EbrsColors.primaryPurple,
                  ),
                ),
                const SizedBox(width: EbrsSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        rental.bicycleCode,
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      const SizedBox(height: EbrsSpacing.xs),
                      Text(
                        rental.stationName ?? 'Station not provided',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: EbrsSpacing.md),
        Container(
          padding: const EdgeInsets.all(EbrsSpacing.md),
          decoration: BoxDecoration(
            color: EbrsColors.purpleTint,
            borderRadius: BorderRadius.circular(EbrsRadius.medium),
          ),
          child: const Text(
            'Return the bicycle to a designated EBRS station before ending '
            'your rental.',
          ),
        ),
        if (_actionError != null) ...[
          const SizedBox(height: EbrsSpacing.md),
          _MessageBanner(message: _actionError!),
        ],
        const SizedBox(height: EbrsSpacing.xl),
        EbrsPrimaryButton(
          isLoading: _isEnding,
          onPressed: _isEnding ? null : () => _confirmEnd(rental),
          child: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.stop_circle_outlined),
              SizedBox(width: EbrsSpacing.sm),
              Text('End rental'),
            ],
          ),
        ),
        const SizedBox(height: EbrsSpacing.md),
        OutlinedButton(
          onPressed: _isEnding ? null : _refresh,
          child: const Text('Refresh status'),
        ),
      ],
    );
  }

  Future<void> _confirmEnd(Rental rental) async {
    final confirmed = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(
            EbrsSpacing.page,
            EbrsSpacing.md,
            EbrsSpacing.page,
            EbrsSpacing.xl,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'End this rental?',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: EbrsSpacing.md),
              const Text(
                'The server will calculate the final rental duration and fee.',
              ),
              const SizedBox(height: EbrsSpacing.lg),
              FilledButton(
                style: FilledButton.styleFrom(
                  backgroundColor: EbrsColors.errorText,
                ),
                onPressed: () => Navigator.of(context).pop(true),
                child: const Text('Confirm end rental'),
              ),
              const SizedBox(height: EbrsSpacing.sm),
              OutlinedButton(
                onPressed: () => Navigator.of(context).pop(false),
                child: const Text('Keep riding'),
              ),
            ],
          ),
        ),
      ),
    );
    if (confirmed == true) await _endRental(rental);
  }

  Future<void> _endRental(Rental rental) async {
    if (_isEnding) return;
    setState(() {
      _isEnding = true;
      _actionError = null;
    });
    try {
      final result = await ref
          .read(rentalWorkflowProvider)
          .endRental(rental.id);
      ref.invalidate(activeRentalProvider);
      if (mounted) {
        context.go(AppRoutes.rentalCompleted, extra: result);
      }
    } on ApiException catch (error) {
      if (mounted) setState(() => _actionError = error.message);
    } on RentalOutcomeUnconfirmedException catch (error) {
      if (mounted) setState(() => _actionError = error.message);
    } finally {
      if (mounted) setState(() => _isEnding = false);
    }
  }

  Future<void> _refresh() async {
    setState(() => _refreshError = null);
    ref.invalidate(activeRentalProvider);
    try {
      await ref.read(activeRentalProvider.future);
    } on ApiException catch (error) {
      if (mounted) setState(() => _refreshError = error.message);
    }
  }

  String _errorMessage(Object? error) =>
      error is ApiException ? error.message : 'Please try again.';
}

class _ActiveStatusChip extends StatelessWidget {
  const _ActiveStatusChip();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: EbrsSpacing.md,
        vertical: EbrsSpacing.xs,
      ),
      decoration: BoxDecoration(
        color: EbrsColors.softPink,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: EbrsColors.border),
      ),
      child: const Text(
        'ACTIVE',
        style: TextStyle(
          color: EbrsColors.primaryPink,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class _StatusPanel extends StatelessWidget {
  const _StatusPanel({
    required this.icon,
    required this.message,
    required this.detail,
    required this.actionLabel,
    required this.onPressed,
  });

  final IconData icon;
  final String message;
  final String detail;
  final String actionLabel;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(EbrsSpacing.xl),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 44, color: EbrsColors.primaryPurple),
            const SizedBox(height: EbrsSpacing.md),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: EbrsSpacing.sm),
            Text(
              detail,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: EbrsSpacing.lg),
            FilledButton(onPressed: onPressed, child: Text(actionLabel)),
          ],
        ),
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: EbrsSpacing.md),
      padding: const EdgeInsets.all(EbrsSpacing.md),
      decoration: BoxDecoration(
        color: EbrsColors.errorBackground,
        borderRadius: BorderRadius.circular(EbrsRadius.medium),
      ),
      child: Text(message, style: const TextStyle(color: EbrsColors.errorText)),
    );
  }
}

String _formatElapsed(Duration duration) {
  final hours = duration.inHours.toString().padLeft(2, '0');
  final minutes = duration.inMinutes.remainder(60).toString().padLeft(2, '0');
  final seconds = duration.inSeconds.remainder(60).toString().padLeft(2, '0');
  return '$hours:$minutes:$seconds';
}
