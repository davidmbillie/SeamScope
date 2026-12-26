# SeamScope

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23903535.svg)](https://doi.org/10.5281/zenodo.23903535)

SeamScope is a minimal, reproducible mobile-facing cyber-physical testbed for
exploring **selective client substitution** and the evidence retained by
different automated-test routes.

The same Appium scenario can drive two signal routes:

- an **injected route** that supplies a semantic observation through a software
  seam; and
- a **hybrid Bumble/HCI route** in which a hardware-attached runner commands an
  Arduino over USB serial while an Android emulator receives its Bluetooth Low
  Energy observations through a Bumble HCI bridge and physical USB controller.

The routes may produce the same visible behavior, but they exercise different
parts of the evidence path. SeamScope exists to make that difference inspectable.

## Status

This repository is an early research fixture, not an Electronic Logging Device,
ECU emulator, compliance product, or compliance test suite.

Implemented in the first slice:

- React Native 0.87 Android application with stable accessibility identifiers;
- a pure, unit-tested motion-state model;
- deep-link injection (`seamscope://signal?...`) as the software substitution
  seam;
- WebdriverIO/Appium scenario, page objects, and swappable rig controllers;
- newline-delimited serial protocol and an Arduino BLE-peripheral sketch;
- a native Android BLE adapter validated on both a physical tablet and a
  Bumble-backed Android emulator;
- a hybrid route through the emulator HCI boundary, a physical USB Bluetooth
  controller, and the Nano ESP32; and
- evidence-boundary and clean-room design notes.

### Bumble and the hybrid route

[Bumble](https://google.github.io/bumble/) is an open-source Python Bluetooth
stack and toolkit for emulation, testing, experimentation, and interaction
with virtual or physical Bluetooth controllers. Among its supported
configurations, Bumble can expose an HCI transport between the Android
emulator's Bluetooth host stack and an external controller.

SeamScope adopts Bumble's documented
[Android HCI-bridge configuration](https://google.github.io/bumble/platforms/android.html#connecting-a-custom-virtual-controller)
and the topology described in
[Use Case 6](https://google.github.io/bumble/use_cases/use_case_6.html):

```text
Android emulator Bluetooth host
        <-> Bumble HCI bridge
        <-> physical USB Bluetooth controller
        <-> BLE radio
        <-> Nano ESP32 peripheral
```

This is adopted infrastructure, not a bridge mechanism introduced by
SeamScope. Its experimental role is to substitute the physical Android client
while retaining a configured physical controller, radio path, and peripheral
in the route observed by the application. The exact tested configuration,
commands, lifecycle requirements, and observed readiness failures are recorded
in [docs/bumble-route.md](docs/bumble-route.md); Bumble's own documentation
remains the authoritative installation and platform reference.

## Architecture

```text
                               same scenario
                                    |
                      +-------------+-------------+
                      |                           |
              InjectedSignalRig           SerialBleSignalRig
                      |                           |
               Android deep link             USB serial
                      |                           |
                      |                   Nano ESP32 peripheral
                      |                           |
                      |                        BLE radio
                      |                           |
                      |              physical USB BLE controller
                      |                           |
                      |                  Bumble HCI bridge
                      |                           |
                      |             Android emulator Bluetooth host
                      |                           |
                      +------------> React Native app
                                          |
                                  observable app UI
                                          |
                                Appium / UiAutomator2
```

Serial is the laboratory control channel. BLE is part of the physical evidence
path. Appium observes application behavior; it does not own hardware control.

## Repository layout

```text
apps/mobile/              React Native Android application
automation/               WebdriverIO, page objects, scenarios, rig controllers
firmware/seamscope_peripheral/
                          Arduino serial/BLE peripheral
docs/                     Research scope, protocol, and evidence notes
```

## Quick start: injected route

Prerequisites are Node.js 22+, Android Studio/SDK, JDK 17+, and an Android
emulator or device.

```powershell
cd apps/mobile
npm install
npm run android
```

In another shell, after the app is installed:

```powershell
adb shell am start -W -a android.intent.action.VIEW `
  -d "seamscope://signal?speed=8&sequence=1" com.seamscope
```

The application should move from **Activity Log** to **In Motion**. Send a later
sequence with speed zero to close the interval.

See [docs/getting-started.md](docs/getting-started.md) for the complete local
setup and [docs/evidence-model.md](docs/evidence-model.md) for what each route
does and does not support.

The validated emulator-to-physical-controller setup and its observed boundary
failures are recorded in [docs/bumble-route.md](docs/bumble-route.md).

The bounded first study is specified in
[docs/experiment-plan.md](docs/experiment-plan.md).

The completed frozen-study accounting and bounded interpretation are in
[docs/interim-results.md](docs/interim-results.md). The source-separated figure
for the sole valid confirmatory failure is documented in
[docs/sequence46-evidence-chain.md](docs/sequence46-evidence-chain.md).

The paper's lightweight, SACM-compatible verdict projection is implemented as
an illustrative machine-readable companion in
[automation/evidence/claim-assessments/](automation/evidence/claim-assessments/README.md).
It separates execution validity, ordinary test outcome, and claim disposition
across two claims and two passing routes; it is not proposed as a standard.

## Citation

The citable v1.0.0 research artifact combines the tagged source snapshot with
the sanitized pilot evidence package:

> David Billie. *SeamScope: A Minimal Cyber-Physical Testbed for
> Route-Relative Test Evidence*. Version 1.0.0. Zenodo.
> <https://doi.org/10.5281/zenodo.23903535>

Machine-readable citation metadata are available in
[`CITATION.cff`](CITATION.cff).

For daily development, open [SeamScope.code-workspace](SeamScope.code-workspace)
and follow [docs/vscode-workflow.md](docs/vscode-workflow.md).

The checked-in Android debug keystore is a conventional development key that
supports reproducible local debug builds. It must not be used to sign a
production release.

## Continuous integration

The [hosted GitHub Actions workflow](.github/workflows/hosted-ci.yml) checks mobile unit tests, lint and
TypeScript, automation and evidence-record validation, Android debug APK
assembly, and Nano ESP32 firmware compilation. It also downloads the published
v1.0.0 evidence archive and verifies its checksum and internal inventory.

The hosted workflow also boots an Android 14 emulator and runs the healthy
semantic injection scenario with the existing Appium suite. This exercises
the injected observation path and downstream UI without external hardware.
The workflow also exercises the healthy, malformed and dropped-notification
recovery scenarios through a Python BLE peripheral and an emulated ESP32
firmware build. Both use virtual Bluetooth controllers and run on hosted
infrastructure. See [docs/virtual-ble-routes.md](docs/virtual-ble-routes.md)
for their topology, build differences, compatibility adaptation and validation.
Physical BLE delivery and USB serial control require the corresponding hardware
apparatus. These development checks are separate from the frozen pilot results.

## Project rule

> Include no component unless it changes the evidence claim.

Internally, this is known as the “enough almonds” rule.

## License

SeamScope is available under the [MIT License](LICENSE).
