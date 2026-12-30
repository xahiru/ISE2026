import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../../../../app/app_providers.dart';
import '../../../../app/router/app_routes.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../domain/rental_qr_code.dart';
import 'rental_preview_page.dart';

class QrScannerPage extends ConsumerStatefulWidget {
  const QrScannerPage({super.key});

  @override
  ConsumerState<QrScannerPage> createState() => _QrScannerPageState();
}

class _QrScannerPageState extends ConsumerState<QrScannerPage> {
  final _controller = MobileScannerController(
    detectionSpeed: DetectionSpeed.noDuplicates,
    formats: const [BarcodeFormat.qrCode],
  );
  var _isSubmitting = false;
  String? _scanMessage;
  String? _lastRejectedCode;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: EbrsColors.primaryText,
      body: Stack(
        fit: StackFit.expand,
        children: [
          MobileScanner(
            controller: _controller,
            onDetect: _onDetect,
            errorBuilder: _cameraError,
          ),
          const ColoredBox(color: Color.fromARGB(90, 0, 0, 0)),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(
                EbrsSpacing.page,
                EbrsSpacing.md,
                EbrsSpacing.page,
                EbrsSpacing.xl,
              ),
              child: Column(
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      _RoundScannerButton(
                        tooltip: 'Close scanner',
                        icon: Icons.close,
                        onPressed: () => context.go(AppRoutes.home),
                      ),
                      Text(
                        'Scan bicycle QR',
                        style: Theme.of(context).textTheme.titleLarge
                            ?.copyWith(color: EbrsColors.white),
                      ),
                      ValueListenableBuilder<MobileScannerState>(
                        valueListenable: _controller,
                        builder: (context, state, _) {
                          final isOn = state.torchState == TorchState.on;
                          final available =
                              state.torchState != TorchState.unavailable;
                          return _RoundScannerButton(
                            tooltip: 'Toggle flashlight',
                            icon: isOn
                                ? Icons.flashlight_on
                                : Icons.flashlight_off,
                            onPressed: available ? _toggleTorch : null,
                          );
                        },
                      ),
                    ],
                  ),
                  Expanded(
                    child: Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _ScanFrame(isSubmitting: _isSubmitting),
                          const SizedBox(height: EbrsSpacing.xl),
                          const Text(
                            'Place the bicycle QR code inside the frame',
                            textAlign: TextAlign.center,
                            style: TextStyle(
                              color: EbrsColors.white,
                              fontSize: 15,
                              height: 1.47,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(EbrsSpacing.lg),
                    decoration: BoxDecoration(
                      color: EbrsColors.white,
                      borderRadius: BorderRadius.circular(EbrsRadius.large),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Icon(
                              Icons.verified_outlined,
                              color: EbrsColors.primaryPurple,
                            ),
                            const SizedBox(width: EbrsSpacing.sm),
                            Expanded(
                              child: Text(
                                _scanMessage ??
                                    'Scanning only identifies the bicycle. '
                                        'You will review pricing and confirm '
                                        'before the ride starts.',
                                style: Theme.of(context).textTheme.bodyMedium,
                              ),
                            ),
                          ],
                        ),
                        if (_isSubmitting) ...[
                          const SizedBox(height: EbrsSpacing.md),
                          const Row(
                            children: [
                              SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              ),
                              SizedBox(width: EbrsSpacing.sm),
                              Text('Checking bicycle…'),
                            ],
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _cameraError(BuildContext context, MobileScannerException error) {
    final message = switch (error.errorCode) {
      MobileScannerErrorCode.permissionDenied =>
        'Camera access is turned off. Enable camera permission in your device '
            'settings to scan a bicycle.',
      MobileScannerErrorCode.unsupported =>
        'No supported camera is available on this device.',
      _ =>
        'The camera could not be started. Check camera access and try again.',
    };

    return ColoredBox(
      color: EbrsColors.primaryText,
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(EbrsSpacing.xl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.no_photography_outlined,
                size: 40,
                color: EbrsColors.white,
              ),
              const SizedBox(height: EbrsSpacing.md),
              Text(
                message,
                textAlign: TextAlign.center,
                style: const TextStyle(color: EbrsColors.white),
              ),
              const SizedBox(height: EbrsSpacing.md),
              OutlinedButton(
                onPressed: _retryCamera,
                child: const Text('Try camera again'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _onDetect(BarcodeCapture capture) async {
    if (_isSubmitting) return;
    String? rawValue;
    for (final barcode in capture.barcodes) {
      if (barcode.rawValue != null) {
        rawValue = barcode.rawValue;
        break;
      }
    }
    if (rawValue == null) return;

    final qrCode = RentalQrCode.normalize(rawValue);
    if (qrCode == null) {
      if (_lastRejectedCode != rawValue) {
        _lastRejectedCode = rawValue;
        setState(() {
          _scanMessage = 'This QR code format is not supported.';
        });
      }
      return;
    }

    _lastRejectedCode = null;
    setState(() {
      _isSubmitting = true;
      _scanMessage = null;
    });

    try {
      final preview = await ref
          .read(rentalRepositoryProvider)
          .scanBicycle(qrCode);
      await _controller.stop();
      if (!mounted) return;
      await context.push(
        AppRoutes.rentalPreview,
        extra: RentalPreviewRouteArgs(preview: preview, qrCode: qrCode),
      );
      if (!mounted) return;
      await _controller.start();
      if (mounted) {
        setState(() {
          _isSubmitting = false;
        });
      }
    } on ApiException catch (error) {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
          _scanMessage = error.message;
        });
      }
    } on MobileScannerException catch (error) {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
          _scanMessage = error.errorCode.message;
        });
      }
    }
  }

  Future<void> _toggleTorch() async {
    try {
      await _controller.toggleTorch();
    } on MobileScannerException catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(error.errorCode.message)));
      }
    }
  }

  Future<void> _retryCamera() async {
    try {
      await _controller.start();
    } on MobileScannerException catch (error) {
      if (mounted) {
        setState(() {
          _scanMessage = error.errorCode.message;
        });
      }
    }
  }
}

class _RoundScannerButton extends StatelessWidget {
  const _RoundScannerButton({
    required this.tooltip,
    required this.icon,
    required this.onPressed,
  });

  final String tooltip;
  final IconData icon;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: tooltip,
      onPressed: onPressed,
      style: IconButton.styleFrom(
        backgroundColor: EbrsColors.white.withValues(alpha: 0.15),
        foregroundColor: EbrsColors.white,
        disabledForegroundColor: EbrsColors.white.withValues(alpha: 0.4),
        fixedSize: const Size(44, 44),
      ),
      icon: Icon(icon, size: 22),
    );
  }
}

class _ScanFrame extends StatelessWidget {
  const _ScanFrame({required this.isSubmitting});

  final bool isSubmitting;

  @override
  Widget build(BuildContext context) {
    const color = EbrsColors.primaryPink;
    return SizedBox(
      width: 260,
      height: 260,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Container(
            decoration: BoxDecoration(
              color: EbrsColors.white.withValues(alpha: 0.05),
              border: Border.all(
                color: EbrsColors.white.withValues(alpha: 0.2),
              ),
              borderRadius: BorderRadius.circular(EbrsRadius.medium),
            ),
          ),
          Icon(
            isSubmitting ? Icons.qr_code_scanner : Icons.qr_code_2,
            size: 72,
            color: EbrsColors.white.withValues(alpha: 0.3),
          ),
          const Positioned(
            top: 0,
            left: 0,
            child: _ScanCorner(color: color, top: true, left: true),
          ),
          const Positioned(
            top: 0,
            right: 0,
            child: _ScanCorner(color: color, top: true, left: false),
          ),
          const Positioned(
            bottom: 0,
            left: 0,
            child: _ScanCorner(color: color, top: false, left: true),
          ),
          const Positioned(
            bottom: 0,
            right: 0,
            child: _ScanCorner(color: color, top: false, left: false),
          ),
        ],
      ),
    );
  }
}

class _ScanCorner extends StatelessWidget {
  const _ScanCorner({
    required this.color,
    required this.top,
    required this.left,
  });

  final Color color;
  final bool top;
  final bool left;

  @override
  Widget build(BuildContext context) {
    final sides = BorderSide(color: color, width: 4);
    return Container(
      width: 32,
      height: 32,
      decoration: BoxDecoration(
        border: Border(
          top: top ? sides : BorderSide.none,
          bottom: top ? BorderSide.none : sides,
          left: left ? sides : BorderSide.none,
          right: left ? BorderSide.none : sides,
        ),
        borderRadius: BorderRadius.only(
          topLeft: top && left
              ? const Radius.circular(EbrsRadius.medium)
              : Radius.zero,
          topRight: top && !left
              ? const Radius.circular(EbrsRadius.medium)
              : Radius.zero,
          bottomLeft: !top && left
              ? const Radius.circular(EbrsRadius.medium)
              : Radius.zero,
          bottomRight: !top && !left
              ? const Radius.circular(EbrsRadius.medium)
              : Radius.zero,
        ),
      ),
    );
  }
}
