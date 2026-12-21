# Known Issues and Pending Engineering Work

## KI-01: System clock synchronization

Status: Open

NTP service is active, but system clock synchronization
is reported as unsuccessful.

Investigate network connectivity, time service
configuration and time server reachability.

## KI-02: RTC retention

Status: Open

RTC reports a date in January 1970.

Investigate RTC configuration and hardware time
retention. Root cause has not been established.

## KI-03: Sensor extrinsic calibration

Status: Pending validation

The sensor_frames.yaml bench configuration contains
temporary placeholder transforms.

These must not be treated as calibrated extrinsics.

## KI-04: Sensor temporal synchronization

Status: Pending validation

Historical timestamp characterization and association
evidence exists.

Physical synchronization accuracy has not been fully
established.

## KI-05: Sensor health monitor logic

Status: Review required

Review invalid and zero source timestamps, duplicate
timestamp handling and initial fault transitions.

Existing regression tests pass, but do not establish
complete fault coverage.

## KI-06: Timing analyzer report formatting

Status: Open

A previously identified sample-count report formatting
issue requires a separate correction and regression test.

## KI-07: Independent external backup

Status: Deferred

All current backups remain on the internal NVMe SSD.

## KI-08: Python dependency reproducibility

Status: Documented limitation

pymavlink is available in the user-local Python
environment.

Its rosdep key is unresolved on the current platform.

pyrealsense2 is not installed and is not required by
the current active Python source.

## KI-09: Supplemental capture validity

Status: Unverified

Three supplemental recording sessions were preserved
with verified file integrity.

Their small CSV files may contain only headers.
Scientific usefulness has not been established.

## KI-10: Localization and navigation development

Status: Pending

Workspace organization does not establish autonomous
navigation capability or flight readiness.

Further sensor validation and system development are
required before operational use.
