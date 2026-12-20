import 'package:flutter/services.dart';

abstract class KeyService {
  Future<bool> isBiometricAvailable();
  Future<void> createDeviceKey();
  Future<void> createApprovalKey();
  Future<String> devicePublicKeyDer();
  Future<String> approvalPublicKeyDer();
  Future<List<int>> signWithDeviceKey(List<int> bytes);
  Future<List<int>> signWithApprovalKey(List<int> bytes);
}

class PlatformKeyService implements KeyService {
  PlatformKeyService({MethodChannel? channel})
      : _channel = channel ??
            const MethodChannel('ng.chdc.counselling/identity_keys');

  final MethodChannel _channel;

  Future<dynamic> _call(String method, [Map<String, dynamic>? arguments]) =>
      _channel.invokeMethod(method, arguments);

  @override
  Future<bool> isBiometricAvailable() async =>
      (await _call('isBiometricAvailable') as bool? ?? false);

  @override
  Future<void> createDeviceKey() async {
    await _call('createDeviceKey');
  }

  @override
  Future<void> createApprovalKey() async {
    await _call('createApprovalKey');
  }

  @override
  Future<String> devicePublicKeyDer() async =>
      await _call('devicePublicKeyDer') as String;

  @override
  Future<String> approvalPublicKeyDer() async =>
      await _call('approvalPublicKeyDer') as String;

  @override
  Future<List<int>> signWithDeviceKey(List<int> bytes) async {
    final signature =
        await _call('signWithDeviceKey', {'bytes': bytes}) as List<Object?>;
    return signature.cast<int>();
  }

  @override
  Future<List<int>> signWithApprovalKey(List<int> bytes) async {
    final signature =
        await _call('signWithApprovalKey', {'bytes': bytes}) as List<Object?>;
    return signature.cast<int>();
  }
}
