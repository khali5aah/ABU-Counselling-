import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../config/routes.dart';
import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../../widgets/error_banner.dart';
import '../../../widgets/primary_button.dart';
import '../auth_controller.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();

  bool _passwordVisible = false;
  bool _loading = false;
  String? _error;
  String? _selectedAccountType;

  @override
  void dispose() {
    _usernameController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _handleLogin() async {
    final username = _usernameController.text.trim();
    final password = _passwordController.text;

    if (username.isEmpty || password.isEmpty) {
      setState(() {
        _error = 'Please enter both username/email and password.';
      });
      return;
    }

    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final api = context.read<ApiClient>();
      final session = await api.loginM3(
        username: username.toLowerCase(),
        password: password,
      );

      if (!mounted) return;

      if (session.accountType != _selectedAccountType) {
        await api.logout();
        if (!mounted) return;
        final actualRole = session.accountType == 'emergency_contact'
            ? 'emergency contact'
            : 'student';
        final selectedRole = _selectedAccountType == 'emergency_contact'
            ? 'emergency contact'
            : 'student';
        setState(() {
          _error = 'This account is for a $actualRole. '
              'Choose “Login as $actualRole” instead of “Login as $selectedRole”.';
        });
        return;
      }

      context.read<AuthController>().setAccountType(session.accountType);
      Navigator.pushNamedAndRemoveUntil(
        context,
        Routes.home,
        (_) => false,
      );
    } on ApiException catch (exception) {
      if (!mounted) return;
      setState(() {
        if (exception.code == 'wrong_device') {
          _error =
              'This account is registered on another phone. Visit the office to move it.';
        } else if (exception.code == 'stale_request') {
          _error = 'Set your phone date and time to automatic, then try again.';
        } else {
          _error = exception.message;
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'An unexpected error occurred. Please try again.';
      });
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Sign In'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24.0),
          child: _selectedAccountType == null
              ? _buildAccountTypeSelection(context)
              : _buildCredentialsForm(context),
        ),
      ),
    );
  }

  Widget _buildAccountTypeSelection(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 20),
          Text(
            'Choose how to sign in',
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 8),
          Text(
            'Select the account type you are using.',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Colors.grey[600],
                ),
          ),
          const SizedBox(height: 32),
          OutlinedButton.icon(
            onPressed: () => setState(() => _selectedAccountType = 'student'),
            icon: const Icon(Icons.school_outlined),
            label: const Text('Login as Student'),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(52),
            ),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () =>
                setState(() => _selectedAccountType = 'emergency_contact'),
            icon: const Icon(Icons.contact_emergency_outlined),
            label: const Text('Login as Emergency Contact'),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(52),
            ),
          ),
          const SizedBox(height: 24),
          _buildGetStartedLink(),
        ],
      );

  Widget _buildCredentialsForm(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 20),
          Text(
            _selectedAccountType == 'emergency_contact'
                ? 'Login as Emergency Contact'
                : 'Login as Student',
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 8),
          Text(
            'Sign in to continue.',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Colors.grey[600],
                ),
          ),
          const SizedBox(height: 32),
          TextField(
            controller: _usernameController,
            textInputAction: TextInputAction.next,
            keyboardType: TextInputType.emailAddress,
            autofillHints: const [AutofillHints.username],
            decoration: const InputDecoration(
              labelText: 'Username or Email',
              border: OutlineInputBorder(),
              prefixIcon: Icon(Icons.person_outline),
            ),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _passwordController,
            obscureText: !_passwordVisible,
            textInputAction: TextInputAction.done,
            onSubmitted: (_) => _handleLogin(),
            autofillHints: const [AutofillHints.password],
            decoration: InputDecoration(
              labelText: 'Password',
              border: const OutlineInputBorder(),
              prefixIcon: const Icon(Icons.lock_outline),
              suffixIcon: IconButton(
                tooltip: _passwordVisible ? 'Hide password' : 'Show password',
                icon: Icon(
                  _passwordVisible ? Icons.visibility_off : Icons.visibility,
                ),
                onPressed: () {
                  setState(() => _passwordVisible = !_passwordVisible);
                },
              ),
            ),
          ),
          const SizedBox(height: 20),
          if (_error != null) ...[
            ErrorBanner(message: _error!),
            const SizedBox(height: 20),
          ],
          PrimaryButton(
            label: 'Sign In',
            isLoading: _loading,
            onPressed: _handleLogin,
          ),
          TextButton(
            onPressed: _loading
                ? null
                : () => setState(() {
                      _selectedAccountType = null;
                      _error = null;
                    }),
            child: const Text('Choose a different account type'),
          ),
          _buildGetStartedLink(),
        ],
      );

  Widget _buildGetStartedLink() => Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Text("Don't have an account?"),
          TextButton(
            onPressed: () => Navigator.pushNamed(context, Routes.phone),
            child: const Text('Get Started'),
          ),
        ],
      );
}
