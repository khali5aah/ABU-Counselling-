import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:chdc_counselling/core/secuirty/key_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('ng.chdc.counselling/identity_keys');
  final messenger =
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;

  test('decodes Android ByteArray signatures as integer lists', () async {
    final calls = <MethodCall>[];
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls.add(call);
      return Uint8List.fromList([0, 127, 255]);
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

    final service = PlatformKeyService(channel: channel);
    final deviceSignature = await service.signWithDeviceKey([1, 2, 3]);
    final approvalSignature = await service.signWithApprovalKey([4, 5, 6]);

    expect(deviceSignature, orderedEquals([0, 127, 255]));
    expect(approvalSignature, orderedEquals([0, 127, 255]));
    expect(calls.map((call) => call.method), [
      'signWithDeviceKey',
      'signWithApprovalKey',
    ]);
    expect(calls.first.arguments, {
      'bytes': [1, 2, 3]
    });
  });
}
