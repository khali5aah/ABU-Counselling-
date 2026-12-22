import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../../config/env.dart';
import '../../../config/routes.dart';
import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/validation/validators.dart';
import '../../../core/secuirty/age_key_service.dart';
import '../../../core/secuirty/key_service.dart';
import '../../../core/storage/protected_number_storage.dart';
import '../../../widgets/error_banner.dart';
import '../../../widgets/primary_button.dart';
import '../auth_controller.dart';

class AccountSetupScreen extends StatefulWidget {
  const AccountSetupScreen({required this.args, super.key});

  final SetupArgs args;

  @override
  State<AccountSetupScreen> createState() => _AccountSetupScreenState();
}

class _AccountSetupScreenState extends State<AccountSetupScreen> {
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmController = TextEditingController();
  String? _usernameError;
  String? _passwordError;
  String? _confirmError;
  String? _error;
  bool _passwordVisible = false;
  bool _confirmVisible = false;
  bool _loading = false;
  bool _confirmingLeave = false;
  bool _accountCreated = false;
  String _currentStep = 'account setup';

  @override
  void dispose() {
    _usernameController.dispose();
    _passwordController.dispose();
    _confirmController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final isLinkingExisting =
        context.read<AuthController>().accountType == 'emergency_contact';
    final isStudentClaim = widget.args.claimType == 'registration' ||
        widget.args.claimType == 'student';
    final isContactClaim = widget.args.claimType == 'emergency_contact';

    if (!isLinkingExisting && !isStudentClaim && !isContactClaim) {
      setState(() => _error = 'This claim cannot be activated.');
      return;
    }
    if (isLinkingExisting && !isContactClaim) {
      setState(() => _error = 'This claim cannot be linked to this account.');
      return;
    }

    if (!isLinkingExisting) {
      setState(() {
        _usernameError = usernameError(_usernameController.text);
        _passwordError = passwordError(_passwordController.text);
        _confirmError = confirmPasswordError(
          _passwordController.text,
          _confirmController.text,
        );
        _error = null;
      });

      if (_usernameError != null ||
          _passwordError != null ||
          _confirmError != null) {
        return;
      }
    }

    setState(() => _loading = true);
    try {
      final api = context.read<ApiClient>();
      if (isLinkingExisting) {
        _currentStep = 'linking your verified registration';
        await api.linkExistingClaim(widget.args.challengeId);
      } else {
        if (!_accountCreated) {
          String? sharePublicKey;
          if (!Env.useMock) {
            _currentStep = 'checking device security';
            final keyService = PlatformKeyService();
            if (!await keyService.isBiometricAvailable()) {
              if (!mounted) return;
              setState(() {
                _error =
                    'Set up fingerprint or face unlock before creating your account.';
              });
              return;
            }
            _currentStep = 'creating your device security keys';
            await keyService.createDeviceKey();
            await keyService.createApprovalKey();
            if (isContactClaim) {
              _currentStep = 'preparing your encrypted contact key';
              sharePublicKey = await AgeKeyService().createAndStoreRecipient();
            }
          }
          _currentStep = 'activating your verified registration';
          await api.activateClaim(
            challengeId: widget.args.challengeId,
            username: _usernameController.text.trim().toLowerCase(),
            password: _passwordController.text,
            claimType: widget.args.claimType,
            sharePublicKey: sharePublicKey,
          );
          _accountCreated = true;
        }

        if (!Env.useMock) {
          _currentStep = 'signing in to your new account';
        }
        final accountType = Env.useMock
            ? (isStudentClaim ? 'student' : 'emergency_contact')
            : (await api.loginM3(
                username: _usernameController.text.trim().toLowerCase(),
                password: _passwordController.text,
              ))
                .accountType;
        if (isStudentClaim) {
          _currentStep = 'protecting your phone details on this device';
          await ProtectedNumberStorage().saveStudentNumbers(
            ownNumber: widget.args.phoneNumber,
            contactNumber: widget.args.ecPhoneNumber,
          );
        }
        if (!mounted) return;
        context.read<AuthController>().setAccountType(accountType);
      }

      if (!mounted) return;
      Navigator.pushNamedAndRemoveUntil(
        context,
        Routes.home,
        (_) => false,
      );
    } on ApiException catch (exception) {
      if (!mounted) return;
      if (exception.code == 'username_taken') {
        setState(() => _usernameError = exception.message);
      } else if (exception.code == 'weak_password') {
        setState(() => _passwordError = exception.message);
      } else {
        setState(
          () => _error = 'Could not complete $_currentStep. '
              '${exception.message}',
        );
      }
    } on PlatformException catch (exception) {
      if (!mounted) return;
      final reason = switch (exception.code) {
        'KEY_ERROR' => 'The device could not create or use its secure key.',
        'BIOMETRIC_ERROR' => 'Device authentication was cancelled or failed.',
        _ => 'A device security operation failed.',
      };
      setState(() => _error = 'Setup stopped while $_currentStep. $reason');
    } on TypeError {
      if (!mounted) return;
      setState(
        () => _error = 'Setup stopped while $_currentStep. '
            'The device returned an invalid security response.',
      );
    } on Exception {
      if (!mounted) return;
      setState(
        () => _error = 'Setup stopped while $_currentStep. '
            'Check your connection and device security settings, then try again.',
      );
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _confirmLeave() async {
    if (_confirmingLeave) return;
    _confirmingLeave = true;
    final leave = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Leave account setup?'),
        content: const Text(
          "You'll need to verify your phone again.",
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Stay'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Leave'),
          ),
        ],
      ),
    );
    _confirmingLeave = false;
    if (leave == true && mounted) {
      Navigator.pushNamedAndRemoveUntil(
        context,
        Routes.welcome,
        (_) => false,
      );
    }
  }

  @override
  Widget build(BuildContext context) => PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, result) {
          if (!didPop) unawaited(_confirmLeave());
        },
        child: Scaffold(
          appBar: AppBar(
            title: Text(
              context.watch<AuthController>().accountType == 'emergency_contact'
                  ? 'Link a student'
                  : 'Create your account',
            ),
          ),
          body: SafeArea(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (context.watch<AuthController>().accountType ==
                      'emergency_contact')
                    const Text(
                      'Link this claim to your existing emergency-contact account.',
                    ),
                  if (context.watch<AuthController>().accountType !=
                      'emergency_contact') ...[
                    TextField(
                      controller: _usernameController,
                      textInputAction: TextInputAction.next,
                      autofillHints: const [AutofillHints.newUsername],
                      decoration: InputDecoration(
                        labelText: 'Username',
                        helperText:
                            '3–30 characters: lowercase letters, digits or _',
                        errorText: _usernameError,
                        errorMaxLines: 3,
                        border: const OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _passwordController,
                      obscureText: !_passwordVisible,
                      textInputAction: TextInputAction.next,
                      autofillHints: const [AutofillHints.newPassword],
                      decoration: InputDecoration(
                        labelText: 'Password',
                        errorText: _passwordError,
                        errorMaxLines: 3,
                        border: const OutlineInputBorder(),
                        suffixIcon: IconButton(
                          tooltip: _passwordVisible
                              ? 'Hide password'
                              : 'Show password',
                          onPressed: () => setState(
                            () => _passwordVisible = !_passwordVisible,
                          ),
                          icon: Icon(
                            _passwordVisible
                                ? Icons.visibility_off
                                : Icons.visibility,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _confirmController,
                      obscureText: !_confirmVisible,
                      textInputAction: TextInputAction.done,
                      onSubmitted: (_) => _submit(),
                      decoration: InputDecoration(
                        labelText: 'Confirm password',
                        errorText: _confirmError,
                        errorMaxLines: 3,
                        border: const OutlineInputBorder(),
                        suffixIcon: IconButton(
                          tooltip: _confirmVisible
                              ? 'Hide password'
                              : 'Show password',
                          onPressed: () => setState(
                            () => _confirmVisible = !_confirmVisible,
                          ),
                          icon: Icon(
                            _confirmVisible
                                ? Icons.visibility_off
                                : Icons.visibility,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
                  if (_error != null) ...[
                    ErrorBanner(message: _error!),
                    const SizedBox(height: 16),
                  ],
                  PrimaryButton(
                    label: context.watch<AuthController>().accountType ==
                            'emergency_contact'
                        ? 'Link claim'
                        : _accountCreated
                            ? 'Sign in'
                            : 'Create account',
                    isLoading: _loading,
                    onPressed: _submit,
                  ),
                ],
              ),
            ),
          ),
        ),
      );
}
