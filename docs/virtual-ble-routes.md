# Hosted virtual BLE routes

The December 26, 2026 exploratory development runs extend SeamScope's execution
routes beyond the v1.0.0 research artifact. Both routes execute the same Android
application and Appium scenario logic on a GitHub-hosted Ubuntu runner using
Android API 34. Neither requires a Bluetooth dongle, Nano, physical Android
device, or self-hosted runner.

## Topologies

```text
virtual-ble
Appium -> TCP control -> Python fixture (Bumble GATT host)
                                |
                          Netsim controller
                                |
                           virtual BLE link
                                |
                          Netsim controller
                                |
                      Android Bluetooth host -> app -> Appium oracle

emulated-firmware
Appium -> TCP console bridge -> esp-emu (compiled Nano sketch)
                                |
                           HCI over TCP
                                |
                         Bumble HCI bridge
                                |
                          Netsim controller
                                |
                           virtual BLE link
                                |
                          Netsim controller
                                |
                      Android Bluetooth host -> app -> Appium oracle
```

The Python peer implements the fixture command and GATT contract. The firmware
peer runs the existing `.ino` source, rebuilt for the Nano ESP32 using
Espressif's Arduino core 3.2.1. The physical pilot used Arduino's core 2.0.13.
The hosted binary consequently has a different build identity. `esp-emu` 1.6.0
intercepts the firmware's BLE controller interface and provides its virtual USB
CDC console. Bumble adapts the HCI transport to Android's Netsim controller.

One startup command requires an explicit accommodation. The bridge acknowledges
`HCI_SET_CONTROLLER_TO_HOST_FLOW_CONTROL_COMMAND` locally because forwarding it
to Netsim terminated the connection. The adaptation is logged, and no claim
about controller-to-host flow-control behavior is supported by this route.
See [Bumble issue #217](https://github.com/google/bumble/issues/217) and the
[Zephyr virtual-controller documentation](https://docs.zephyrproject.org/latest/services/connectivity/bluetooth/bluetooth-tools.html#android-emulator)
for the related compatibility limitation.

## Hosted execution

The [Hosted CI workflow](../.github/workflows/hosted-ci.yml) builds the mobile
release APK, installs the selected peer, and boots one emulator per route.
`run-hosted-virtual.sh` starts the peer once and runs the healthy, malformed,
and dropped-notification recovery scenarios in sequence. Each test resets
fixture and app state and disconnects its BLE session. The job collects logs,
stops its peer processes, and the emulator action shuts down Android.

The firmware preparation script compiles the sketch, assembles its flash
image, verifies the downloaded emulator archive, and captures build hashes.
The diagnostic artifacts contain the fixture output, Appium logs, logcat and
Bluetooth manager state. The firmware route additionally records its build
profile, emulator version and image/ELF checksums.

## Initial validation

The [successful hosted run](https://github.com/davidmbillie/SeamScope/actions/runs/51979610474)
at commit `96d808203c40a4eeb62aa4afdc1f6d282269b18b` passed all eight jobs.

| Scenario | Python virtual BLE | Emulated firmware |
| --- | --- | --- |
| Healthy threshold | PASS | PASS |
| Malformed notification | PASS | PASS |
| Dropped notification recovery | PASS | PASS |

The firmware peer reported `READY SEAMSCOPE_PERIPHERAL`, accepted the existing
control commands and emitted its own notification/status records. Both virtual
routes completed the existing downstream assertions, including the negative
observation window and sequence-gap checks for the dropped case.

Earlier attempts are informative for portability. The pinned physical build
encountered an unhandled debug exception in FreeRTOS scheduler code. A rebuild
with Espressif core 3.3.12 reached Bluetooth initialization but encountered
a vendor-specific HCI error in NimBLE. Core 3.2.1 retained Bluedroid, and the
flow-control adaptation resolved the observed Netsim incompatibility.

## Evidence scope

The routes provide additional opportunities to exercise Android BLE discovery,
GATT subscription, decoding and downstream behavior. The firmware route also
executes the recompiled embedded application and Bluetooth host stack. Both
routes depend on simulated controllers and a virtual link. Physical radio
behavior, hardware integration, native controller behavior, hardware timing
and equivalence to the frozen firmware binary remain outside these observations.

The CI results are development checks. The v1.0.0 pilot evidence and its
physical and hybrid route definitions remain the reference for the original
study. Establishing a validated substitution for a particular physical claim
would require an additional study with that claim and its observation bounds
specified in advance.

## Upstream documentation

- [Bumble Android support](https://google.github.io/bumble/platforms/android.html)
- [Bumble Use Case 3](https://google.github.io/bumble/use_cases/use_case_3.html)
- [Espressif ESP emulator v1.6.0 BLE guide](https://github.com/espressif/esp-emulator/blob/v1.6.0/docs/guides/BLE.md)
