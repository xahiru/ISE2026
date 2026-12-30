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

class RentalPreviewRouteArgs {
  const RentalPreviewRouteArgs({required this.preview, required this.qrCode});

  final RentalPreview preview;
  final String qrCode;
}

class RentalPreviewPage extends ConsumerStatefulWidget {
  const RentalPreviewPage({
    required this.preview,
    required this.qrCode,
    super.key,
  });

  final RentalPreview preview;
  final String qrCode;

  @override
  ConsumerState<RentalPreviewPage> createState() => _RentalPreviewPageState();
}

class _RentalPreviewPageState extends ConsumerState<RentalPreviewPage> {
  var _isStarting = false;
  String? _actionError;

  @override
  Widget build(BuildContext context) {
    final preview = widget.preview;
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Back to scanner',
          onPressed: () => context.pop(),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Confirm your ride'),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(
            EbrsSpacing.page,
            EbrsSpacing.md,
            EbrsSpacing.page,
            EbrsSpacing.xl,
          ),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(EbrsSpacing.lg),
                child: Row(
                  children: [
                    Container(
                      width: 88,
                      height: 80,
                      decoration: BoxDecoration(
                        color: EbrsColors.cardBackground,
                        borderRadius: BorderRadius.circular(EbrsRadius.small),
                      ),
                      child: const Icon(
                        Icons.electric_bike,
                        size: 42,
                        color: EbrsColors.primaryPurple,
                      ),
                    ),
                    const SizedBox(width: EbrsSpacing.md),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            preview.bicycleCode,
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                          const SizedBox(height: EbrsSpacing.xs),
                          Text(
                            preview.stationName ?? 'Station not provided',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          const SizedBox(height: EbrsSpacing.xs),
                          Row(
                            children: [
                              const Icon(
                                Icons.battery_full,
                                size: 18,
                                color: EbrsColors.successText,
                              ),
                              const SizedBox(width: EbrsSpacing.xs),
                              Text('${preview.batteryLevel}% battery'),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: EbrsSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(EbrsSpacing.lg),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Pricing breakdown',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: EbrsSpacing.md),
                    if (preview.pricing case final pricing?) ...[
                      _PricingRow(
                        label: 'Unlock fee',
                        value: _formatCny(pricing.unlockFee),
                      ),
                      _PricingRow(
                        label: 'Per minute',
                        value: '${_formatCny(pricing.pricePerMinute)} / min',
                      ),
                      _PricingRow(
                        label: 'Maximum daily fee',
                        value: pricing.maximumDailyFee == null
                            ? 'No daily cap'
                            : _formatCny(pricing.maximumDailyFee!),
                      ),
                    ] else
                      const Text('Pricing is not available for this bicycle.'),
                    const SizedBox(height: EbrsSpacing.md),
                    Container(
                      padding: const EdgeInsets.all(EbrsSpacing.md),
                      decoration: BoxDecoration(
                        color: EbrsColors.softPink,
                        borderRadius: BorderRadius.circular(EbrsRadius.small),
                      ),
                      child: const Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Icon(
                            Icons.info_outline,
                            size: 20,
                            color: EbrsColors.primaryPurple,
                          ),
                          SizedBox(width: EbrsSpacing.sm),
                          Expanded(
                            child: Text(
                              'Your final cost depends on rental duration '
                              'and is calculated by the server when you end '
                              'the ride.',
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            if (!preview.canStartRental) ...[
              const SizedBox(height: EbrsSpacing.md),
              _MessageCard(
                message: _reasonMessage(preview.reason),
                isError: true,
              ),
            ],
            if (_actionError != null) ...[
              const SizedBox(height: EbrsSpacing.md),
              _MessageCard(message: _actionError!, isError: true),
            ],
            const SizedBox(height: EbrsSpacing.xl),
            EbrsPrimaryButton(
              isLoading: _isStarting,
              onPressed: preview.canStartRental ? _startRental : null,
              child: const Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(Icons.pedal_bike),
                  SizedBox(width: EbrsSpacing.sm),
                  Text('Start rental'),
                ],
              ),
            ),
            const SizedBox(height: EbrsSpacing.md),
            OutlinedButton(
              onPressed: _isStarting ? null : () => context.go(AppRoutes.home),
              child: const Text('Cancel'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _startRental() async {
    if (_isStarting) return;
    setState(() {
      _isStarting = true;
      _actionError = null;
    });

    try {
      final rental = await ref
          .read(rentalWorkflowProvider)
          .startRental(widget.qrCode);
      ref.invalidate(activeRentalProvider);
      if (mounted) {
        context.go(AppRoutes.activeRental, extra: rental);
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _actionError = error.message;
        });
      }
    } on RentalOutcomeUnconfirmedException catch (error) {
      if (mounted) {
        setState(() {
          _actionError = error.message;
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _isStarting = false;
        });
      }
    }
  }

  String _reasonMessage(String? reason) => switch (reason) {
    'BICYCLE_UNAVAILABLE' => 'This bicycle is not currently available.',
    'ACTIVE_RENTAL_EXISTS' =>
      'End your current rental before starting another ride.',
    'PRICING_UNAVAILABLE' => 'Rental pricing is not currently configured.',
    _ => 'This bicycle cannot be rented right now.',
  };
}

class _PricingRow extends StatelessWidget {
  const _PricingRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: EbrsSpacing.md),
      child: Row(
        children: [
          Expanded(
            child: Text(label, style: Theme.of(context).textTheme.bodyMedium),
          ),
          Text(value, style: Theme.of(context).textTheme.bodyLarge),
        ],
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(EbrsSpacing.md),
      decoration: BoxDecoration(
        color: isError
            ? EbrsColors.errorBackground
            : EbrsColors.successBackground,
        borderRadius: BorderRadius.circular(EbrsRadius.medium),
      ),
      child: Text(
        message,
        style: TextStyle(
          color: isError ? EbrsColors.errorText : EbrsColors.successText,
        ),
      ),
    );
  }
}

String _formatCny(double amount) => '¥${amount.toStringAsFixed(2)}';
