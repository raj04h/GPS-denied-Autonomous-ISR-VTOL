# SM-02 — Strix Timestamp Characterization

## Objective
Characterize Strix RAW_IMU timestamp behavior and document
the timestamp-integrity policy for downstream integration.

## Hardware and Firmware
- Flight controller: Strix
- Firmware version: 4.6.1
- Custom firmware identifier: 57591cb8
- MAVLink system ID: 1
- MAVLink component ID: 0
- Serial baud rate: 115200

## Original Capture
- IMU samples: 3042
- Capture duration: approximately 60 seconds
- Nominal stream rate: approximately 50 Hz
- Typical timestamp interval: approximately 20 ms
- Sensor intervals greater than 100 ms: 1
- Abnormal sensor interval: 3659.996 ms
- Corresponding host-arrival interval: 0.636 ms
- Host-arrival intervals greater than 100 ms: 0
- Non-positive sensor intervals: 0
- Non-positive host intervals: 0

## Follow-up Check
- RAW_IMU samples: 160
- SYSTEM_TIME samples: 33
- Non-positive or greater-than-1-second jumps detected: 0
- Duration: approximately 15 seconds

The follow-up did not reproduce the historical anomaly.
The original anomaly's cause remains unresolved.

## Timestamp Policy
1. Preserve RAW_IMU.time_usec unchanged.
2. Record host-monotonic reception time separately.
3. Flag non-positive timestamp deltas.
4. Use 100 ms as a provisional anomaly threshold for the
   nominal 50 Hz stream; validate against requirements.
5. Flag anomalous intervals rather than silently correcting them.
6. Do not treat host-arrival time as physical measurement time.
7. Treat measurement-time integrity as unverified until
   timestamp semantics and continuity are established.
8. Do not claim Strix-to-camera synchronization from this test.

## Decision
Status: CONDITIONALLY ACCEPTED FOR CONTROLLED INTEGRATION.

The historical timestamp anomaly remains unresolved.
Downstream timing-dependent processing must validate timestamps
and explicitly handle flagged intervals.

This report does not certify full timestamp integrity.

## Outstanding
- Establish the cause of the historical timestamp jump, or
  formally accept the unresolved limitation.
- Validate the timestamp policy against downstream requirements.
