import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/app_providers.dart';
import '../../../../app/theme/app_theme.dart';
import '../../../../core/network/api_exception.dart';
import '../../../../core/widgets/ebrs_primary_button.dart';
import '../../../../core/widgets/ebrs_text_field.dart';
import '../providers/auth_session_provider.dart';

enum AuthMode { login, register }

class SplashPage extends StatelessWidget {
  const SplashPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 88,
                height: 88,
                decoration: const BoxDecoration(
                  color: EbrsColors.primaryPink,
                  shape: BoxShape.circle,
                ),
                alignment: Alignment.center,
                child: Text(
                  'EB',
                  style: Theme.of(context).textTheme.headlineLarge
                      ?.copyWith(color: EbrsColors.white),
                ),
              ),
              const SizedBox(height: EbrsSpacing.lg),
              const CircularProgressIndicator(),
            ],
          ),
        ),
      ),
    );
  }
}

class AuthPage extends ConsumerStatefulWidget {
  const AuthPage({required this.initialMode, super.key});

  final AuthMode initialMode;

  @override
  ConsumerState<AuthPage> createState() => _AuthPageState();
}

class _AuthPageState extends ConsumerState<AuthPage> {
  final _loginFormKey = GlobalKey<FormState>();
  final _registerFormKey = GlobalKey<FormState>();
  final _loginEmailController = TextEditingController();
  final _loginPasswordController = TextEditingController();
  final _registerNameController = TextEditingController();
  final _registerEmailController = TextEditingController();
  final _registerPasswordController = TextEditingController();
  final _registerConfirmPasswordController = TextEditingController();
  late AuthMode _mode;
  bool _isLoading = false;
  bool _loginPasswordVisible = false;
  bool _registerPasswordVisible = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _mode = widget.initialMode;
  }

  @override
  void dispose() {
    _loginEmailController.dispose();
    _loginPasswordController.dispose();
    _registerNameController.dispose();
    _registerEmailController.dispose();
    _registerPasswordController.dispose();
    _registerConfirmPasswordController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            EbrsSpacing.page,
            EbrsSpacing.xxl,
            EbrsSpacing.page,
            EbrsSpacing.xxl,
          ),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 430),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      decoration: BoxDecoration(
                        color: EbrsColors.primaryPink,
                        borderRadius: BorderRadius.circular(EbrsRadius.medium),
                      ),
                      alignment: Alignment.center,
                      child: const Icon(
                        Icons.electric_bike,
                        color: EbrsColors.white,
                      ),
                    ),
                    const SizedBox(width: EbrsSpacing.sm),
                    Text(
                      'EBRS',
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                  ],
                ),
                const SizedBox(height: EbrsSpacing.xl),
                Text(
                  'Ride your city',
                  style: Theme.of(context).textTheme.headlineLarge,
                ),
                const SizedBox(height: EbrsSpacing.xs),
                Text(
                  'Discover electric bicycles nearby, scan to unlock, '
                  'and ride with transparent per-minute pricing.',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: EbrsSpacing.xl),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(EbrsSpacing.xl),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        _buildModeTabs(context),
                        const SizedBox(height: EbrsSpacing.lg),
                        if (_mode == AuthMode.login)
                          _buildLoginForm(context)
                        else
                          _buildRegisterForm(context),
                        if (_errorMessage != null) ...[
                          const SizedBox(height: EbrsSpacing.md),
                          Container(
                            padding: const EdgeInsets.all(EbrsSpacing.md),
                            decoration: BoxDecoration(
                              color: EbrsColors.errorBackground,
                              borderRadius: BorderRadius.circular(
                                EbrsRadius.small,
                              ),
                            ),
                            child: Text(
                              _errorMessage!,
                              style: Theme.of(context).textTheme.bodyMedium
                                  ?.copyWith(color: EbrsColors.errorText),
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildModeTabs(BuildContext context) {
    return Container(
      height: 48,
      padding: const EdgeInsets.all(EbrsSpacing.xs),
      decoration: BoxDecoration(
        color: EbrsColors.cardBackground,
        borderRadius: BorderRadius.circular(EbrsRadius.medium),
        border: Border.all(color: EbrsColors.border),
      ),
      child: Row(
        children: [
          Expanded(
            child: _ModeTab(
              label: 'Login',
              selected: _mode == AuthMode.login,
              onTap: () => _switchMode(AuthMode.login),
            ),
          ),
          Expanded(
            child: _ModeTab(
              label: 'Create account',
              selected: _mode == AuthMode.register,
              onTap: () => _switchMode(AuthMode.register),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLoginForm(BuildContext context) {
    return Form(
      key: _loginFormKey,
      child: Column(
        children: [
          EbrsTextField(
            controller: _loginEmailController,
            label: 'Email',
            hint: 'you@university.edu',
            keyboardType: TextInputType.emailAddress,
            textInputAction: TextInputAction.next,
            prefixIcon: const Icon(Icons.mail_outline),
            validator: _validateEmail,
          ),
          const SizedBox(height: EbrsSpacing.lg),
          EbrsTextField(
            controller: _loginPasswordController,
            label: 'Password',
            hint: 'Enter your password',
            obscureText: !_loginPasswordVisible,
            textInputAction: TextInputAction.done,
            prefixIcon: const Icon(Icons.lock_outline),
            validator: (value) {
              if (value == null || value.isEmpty) {
                return 'Enter your password';
              }
              if (utf8.encode(value).length > 72) {
                return 'Password must not exceed 72 UTF-8 bytes';
              }
              return null;
            },
          ),
          TextButton(
            onPressed: () => setState(() {
              _loginPasswordVisible = !_loginPasswordVisible;
            }),
            child: Text(
              _loginPasswordVisible ? 'Hide password' : 'Show password',
            ),
          ),
          const SizedBox(height: EbrsSpacing.sm),
          EbrsPrimaryButton(
            onPressed: _submitLogin,
            isLoading: _isLoading,
            child: const Text('Sign in'),
          ),
        ],
      ),
    );
  }

  Widget _buildRegisterForm(BuildContext context) {
    return Form(
      key: _registerFormKey,
      child: Column(
        children: [
          EbrsTextField(
            controller: _registerNameController,
            label: 'Full name',
            hint: 'Emma Chen',
            textInputAction: TextInputAction.next,
            validator: (value) {
              final name = value?.trim() ?? '';
              if (name.isEmpty) {
                return 'Enter your full name';
              }
              if (name.length > 120) {
                return 'Name must not exceed 120 characters';
              }
              return null;
            },
          ),
          const SizedBox(height: EbrsSpacing.lg),
          EbrsTextField(
            controller: _registerEmailController,
            label: 'Email',
            hint: 'you@university.edu',
            keyboardType: TextInputType.emailAddress,
            textInputAction: TextInputAction.next,
            prefixIcon: const Icon(Icons.mail_outline),
            validator: _validateEmail,
          ),
          const SizedBox(height: EbrsSpacing.lg),
          EbrsTextField(
            controller: _registerPasswordController,
            label: 'Password',
            hint: 'At least 12 characters',
            obscureText: !_registerPasswordVisible,
            textInputAction: TextInputAction.next,
            prefixIcon: const Icon(Icons.lock_outline),
            validator: _validateRegisterPassword,
          ),
          TextButton(
            onPressed: () => setState(() {
              _registerPasswordVisible = !_registerPasswordVisible;
            }),
            child: Text(
              _registerPasswordVisible ? 'Hide password' : 'Show password',
            ),
          ),
          const SizedBox(height: EbrsSpacing.sm),
          EbrsTextField(
            controller: _registerConfirmPasswordController,
            label: 'Confirm password',
            hint: 'Re-enter your password',
            obscureText: !_registerPasswordVisible,
            textInputAction: TextInputAction.done,
            prefixIcon: const Icon(Icons.lock_reset),
            validator: (value) {
              if (value != _registerPasswordController.text) {
                return 'Passwords do not match';
              }
              return null;
            },
          ),
          const SizedBox(height: EbrsSpacing.xl),
          EbrsPrimaryButton(
            onPressed: _submitRegister,
            isLoading: _isLoading,
            child: const Text('Create account'),
          ),
        ],
      ),
    );
  }

  void _switchMode(AuthMode mode) {
    setState(() {
      _mode = mode;
      _errorMessage = null;
    });
    context.go(mode == AuthMode.login ? '/login' : '/register');
  }

  Future<void> _submitLogin() async {
    if (!_loginFormKey.currentState!.validate()) return;
    await _runAuthAction(() {
      return ref
          .read(authRepositoryProvider)
          .login(
            email: _loginEmailController.text,
            password: _loginPasswordController.text,
          );
    });
  }

  Future<void> _submitRegister() async {
    if (!_registerFormKey.currentState!.validate()) return;
    await _runAuthAction(() {
      return ref
          .read(authRepositoryProvider)
          .register(
            name: _registerNameController.text,
            email: _registerEmailController.text,
            password: _registerPasswordController.text,
          );
    });
  }

  Future<void> _runAuthAction(Future<dynamic> Function() action) async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final result = await action();
      await ref.read(authSessionProvider.notifier).applyAuthResult(result);
    } on ApiException catch (error) {
      if (mounted) {
        setState(() => _errorMessage = error.message);
      }
    } on Exception {
      if (mounted) {
        setState(
          () => _errorMessage =
              'Could not complete the request. Please try again.',
        );
      }
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  String? _validateEmail(String? value) {
    final email = value?.trim() ?? '';
    if (email.isEmpty) return 'Enter your email';
    if (email.length > 320 || !email.contains('@') || email.endsWith('@')) {
      return 'Enter a valid email address';
    }
    return null;
  }

  String? _validateRegisterPassword(String? value) {
    final password = value ?? '';
    if (password.length < 12) {
      return 'Password must contain at least 12 characters';
    }
    if (utf8.encode(password).length > 72) {
      return 'Password must not exceed 72 UTF-8 bytes';
    }
    return null;
  }
}

class _ModeTab extends StatelessWidget {
  const _ModeTab({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: selected ? EbrsColors.white : Colors.transparent,
      borderRadius: BorderRadius.circular(EbrsRadius.small),
      elevation: selected ? 1 : 0,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(EbrsRadius.small),
        child: Center(
          child: Text(
            label,
            style: Theme.of(context).textTheme.labelLarge?.copyWith(
              color: selected
                  ? EbrsColors.primaryText
                  : EbrsColors.secondaryText,
            ),
          ),
        ),
      ),
    );
  }
}
