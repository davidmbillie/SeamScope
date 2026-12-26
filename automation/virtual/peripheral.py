"""Virtual GATT peer implementing the fictional SeamScope fixture contract."""

import argparse
import asyncio
import math
import time

from bumble import gatt, hci
from bumble.core import AdvertisingData, UUID
from bumble.device import Device
from bumble.transport import open_transport

NAME = "SeamScope Peripheral"
SERVICE = "7f5a1000-5e4d-4d58-9f6b-8a8e70d86a01"
OBSERVATION = "7f5a1001-5e4d-4d58-9f6b-8a8e70d86a01"
INITIAL_VALUE = b"speed=0.0;sequence=0;sentAtMs=0"


class VirtualPeripheral:
    def __init__(self, device):
        self.device = device
        self.client = None
        self.speed = 0.0
        self.sequence = 0
        self.fault = None
        self.started = time.monotonic()
        self.observation = gatt.Characteristic(
            OBSERVATION,
            gatt.Characteristic.Properties.READ | gatt.Characteristic.Properties.NOTIFY,
            gatt.Characteristic.Permissions.READABLE,
            INITIAL_VALUE,
        )
        device.add_service(gatt.Service(SERVICE, [self.observation]))
        device.on("connection", self.on_connection)

    def emit(self, line):
        print(line, flush=True)
        if self.client is not None and not self.client.is_closing():
            self.client.write((line + "\n").encode())

    def on_connection(self, connection):
        self.emit("BLE CONNECTED")
        connection.on("disconnection", lambda reason: self.emit("BLE DISCONNECTED"))

    async def start(self):
        await self.device.power_on()
        await self.device.start_advertising(
            auto_restart=True,
            advertising_data=bytes(AdvertisingData([
                (AdvertisingData.FLAGS, b"\x06"),
                (AdvertisingData.COMPLETE_LIST_OF_128_BIT_SERVICE_CLASS_UUIDS, bytes(UUID(SERVICE))),
            ])),
            scan_response_data=bytes(AdvertisingData([
                (AdvertisingData.COMPLETE_LOCAL_NAME, NAME.encode()),
            ])),
        )

    async def command(self, line):
        if line == "RESET":
            self.speed = 0.0
            self.sequence = 0
            self.fault = None
            self.observation.value = INITIAL_VALUE
            self.emit("OK RESET")
        elif line == "STATUS":
            self.emit(f"STATUS SPEED {self.speed:.1f} SEQUENCE {self.sequence}")
        elif line in ("FAULT DROP_NEXT", "FAULT MALFORM_NEXT"):
            self.fault = line.split()[1]
            self.emit(f"OK {line}")
        elif line.startswith("SPEED "):
            try:
                speed = float(line[6:])
                if not math.isfinite(speed) or speed < 0:
                    raise ValueError()
            except ValueError:
                self.emit("ERROR INVALID_SPEED")
                return
            self.speed = speed
            self.sequence += 1
            self.emit(f"OK SPEED {speed:.1f}")
            fault, self.fault = self.fault, None
            if fault == "DROP_NEXT":
                self.emit(f"DROP {self.sequence}")
                return
            if fault == "MALFORM_NEXT":
                payload = f"speed=not-a-number;sequence={self.sequence}"
                self.emit(f"MALFORM {self.sequence}")
            else:
                uptime = int((time.monotonic() - self.started) * 1000)
                payload = f"speed={speed:.1f};sequence={self.sequence};sentAtMs={uptime}"
                self.emit(f"TX {self.sequence} SPEED {speed:.1f}")
            self.observation.value = payload.encode()
            await self.device.notify_subscribers(self.observation)
        else:
            self.emit("ERROR UNKNOWN_COMMAND")

    async def handle_client(self, reader, writer):
        if self.client is not None:
            writer.close()
            await writer.wait_closed()
            return
        self.client = writer
        try:
            self.emit("BRIDGE READY")
            while data := await reader.readline():
                line = data.decode().strip()
                if line == "__CLOSE__":
                    break
                await self.command(line)
                await writer.drain()
        finally:
            self.client = None
            writer.close()
            await writer.wait_closed()


async def main(transport, port):
    async with await open_transport(transport) as (source, sink):
        device = Device.with_hci(NAME, hci.Address("F0:F1:F2:F3:F4:F5"), source, sink)
        peripheral = VirtualPeripheral(device)
        await asyncio.wait_for(peripheral.start(), timeout=30)
        async with await asyncio.start_server(peripheral.handle_client, "127.0.0.1", port) as server:
            print("VIRTUAL PERIPHERAL READY", flush=True)
            await server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", default="android-netsim:name=seamscope-peripheral")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    asyncio.run(main(args.transport, args.port))
