Status: resolved
Resolution: The officer delivery test now explicitly makes the SMS sender raise `SmsDeliveryError`.

# CCR 006: Make officer delivery-failure test explicit

## Request

Update `officer.tests.test_officer_api.OfficerApiTests.test_registration_with_contact_creates_paired_claims`
to mock `messaging.get_sms_sender().send` raising `SmsDeliveryError`.

## Why

The shared memory backend now successfully records messages, as required for
automated claim tests. The officer test currently relies on the sender module
being absent and therefore treats every welcome-message send as a failure.

## Invariant

The officer transaction remains committed when an explicitly simulated SMS
delivery failure occurs; a normal memory-backend send succeeds.
