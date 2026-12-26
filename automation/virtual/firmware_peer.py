"""Connect the ESP32 emulator's HCI and console to the hosted test rig."""

import argparse
import asyncio
import logging
import os

from bumble.bridge import HCI_Bridge
from bumble import hci
from bumble.transport import open_transport


class FirmwareConsole:
    def __init__(self, process):
        self.process = process
        self.client = None
        self.ready = asyncio.Event()

    async def read_output(self):
        while data := await self.process.stdout.readline():
            line = data.decode(errors="replace").strip()
            print(line, flush=True)
            if line == "READY SEAMSCOPE_PERIPHERAL":
                self.ready.set()
            if self.client is not None and not self.client.is_closing():
                self.client.write(data.rstrip(b"\r\n") + b"\n")
                await self.client.drain()
        raise RuntimeError(f"Firmware console closed (exit {await self.process.wait()})")

    async def handle_client(self, reader, writer):
        if self.client is not None:
            writer.close()
            await writer.wait_closed()
            return
        self.client = writer
        try:
            writer.write(b"BRIDGE READY\n")
            await writer.drain()
            while data := await reader.readline():
                if data.strip() == b"__CLOSE__":
                    break
                self.process.stdin.write(data)
                await self.process.stdin.drain()
        finally:
            self.client = None
            writer.close()
            await writer.wait_closed()


def adapt_flow_control(packet):
    # RootCanal's controller can close the stream on this initialization
    # command (Bumble issue #217). Its virtual link does not implement the
    # physical controller's host-flow-control behavior. Acknowledge the
    # configuration locally and make that substitution visible in the log.
    if isinstance(packet, hci.HCI_Set_Controller_To_Host_Flow_Control_Command):
        logging.warning("Virtual HCI adaptation: acknowledged controller-to-host flow control locally")
        response = hci.HCI_Command_Complete_Event(
            num_hci_command_packets=1,
            command_opcode=packet.op_code,
            return_parameters=hci.HCI_StatusReturnParameters(hci.HCI_ErrorCode.SUCCESS),
        )
        return bytes(response), True
    return None


async def main(args):
    # Netsim provides the virtual radio and controller. The HCI bridge connects
    # that controller to the Bluetooth host inside the emulated ESP32.
    async with await open_transport(args.transport) as (controller_source, controller_sink):
        async with await open_transport("tcp-server:127.0.0.1:9544") as (host_source, host_sink):
            HCI_Bridge(host_source, host_sink, controller_source, controller_sink,
                       host_to_controller_filter=adapt_flow_control)
            process = await asyncio.create_subprocess_exec(
                args.emulator, "--chip", "esp32s3", "--firmware", args.image,
                "--elf", args.elf, "--ble-hci", "tcp:127.0.0.1:9544",
                "--console", "usb-cdc", "--log-color", "never", "--net", "user,restrict=yes",
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                env={**os.environ, "ESP_EMU_DISABLE_AUTOUPDATES": "1"},
            )
            console = FirmwareConsole(process)
            output = asyncio.create_task(console.read_output())
            try:
                ready = asyncio.create_task(console.ready.wait())
                done, _ = await asyncio.wait({ready, output}, timeout=120, return_when=asyncio.FIRST_COMPLETED)
                if output in done:
                    await output
                if ready not in done:
                    raise RuntimeError("Firmware did not report readiness within 120 seconds")
                async with await asyncio.start_server(console.handle_client, "127.0.0.1", args.port):
                    print("EMULATED FIRMWARE READY", flush=True)
                    await output
            finally:
                if process.returncode is None:
                    process.terminate()
                    await process.wait()
                output.cancel()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emulator", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--elf", required=True)
    parser.add_argument("--transport", default="android-netsim:name=seamscope-firmware")
    parser.add_argument("--port", type=int, default=8765)
    asyncio.run(main(parser.parse_args()))
