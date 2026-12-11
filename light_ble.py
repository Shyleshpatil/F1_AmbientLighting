import sys
import asyncio
from bleak import BleakClient

BLE_CHAR_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"

# Each podium colour (P1, P2, P3) blinks for this many seconds before cycling to the next.
PODIUM_FLASH_SECONDS = 2
# On/off durations of a single blink within a colour's window.
PODIUM_BLINK_ON = 0.25
PODIUM_BLINK_OFF = 0.25

async def send_color(client, r, g, b):
    color_payload = bytearray([0x7e, 0x00, 0x05, 0x03, r, g, b, 0x00, 0xef])
    await client.write_gatt_char(BLE_CHAR_UUID, color_payload)

async def run_sequence(mac, mode, r, g, b):
    try:
        async with BleakClient(mac) as client:
            # Always wake up the strip first
            power_on_payload = bytearray([0x7e, 0x00, 0x04, 0xf0, 0x00, 0x01, 0xff, 0x00, 0xef])
            await client.write_gatt_char(BLE_CHAR_UUID, power_on_payload)
            await asyncio.sleep(0.1)

            if mode == "SOLID":
                await send_color(client, r, g, b)
                print(f"[BLE] SOLID: RGB({r}, {g}, {b})")

            elif mode == "BLINK_YELLOW":
                for _ in range(3):
                    await send_color(client, 255, 255, 0)
                    await asyncio.sleep(0.5)
                    await send_color(client, 0, 0, 0)
                    await asyncio.sleep(0.5)
                await send_color(client, r, g, b)
                print(f"[BLE] YELLOW FLAG CYCLE: Complete")

            elif mode == "BLINK_RED":
                for _ in range(3):
                    await send_color(client, 255, 0, 0)
                    await asyncio.sleep(0.5)
                    await send_color(client, 0, 0, 0)
                    await asyncio.sleep(0.5)
                await send_color(client, r, g, b)
                print(f"[BLE] RED FLAG CYCLE: Complete")

    except Exception as e:
        print(f"[BLE Error] {e}")

async def run_podium(mac, colors):
    """Hold one BLE connection open and cycle through the podium colours
    (P1, P2, P3), blinking each for PODIUM_FLASH_SECONDS, until the process
    is stopped."""
    # Number of on/off blinks that fit in each colour's window.
    blinks_per_color = max(1, int(PODIUM_FLASH_SECONDS / (PODIUM_BLINK_ON + PODIUM_BLINK_OFF)))
    try:
        async with BleakClient(mac) as client:
            power_on_payload = bytearray([0x7e, 0x00, 0x04, 0xf0, 0x00, 0x01, 0xff, 0x00, 0xef])
            await client.write_gatt_char(BLE_CHAR_UUID, power_on_payload)
            await asyncio.sleep(0.1)

            print(f"[BLE] PODIUM CELEBRATION started ({len(colors)} colours, blinking {PODIUM_FLASH_SECONDS}s each)")
            while True:
                for (r, g, b) in colors:
                    for _ in range(blinks_per_color):
                        await send_color(client, r, g, b)
                        await asyncio.sleep(PODIUM_BLINK_ON)
                        await send_color(client, 0, 0, 0)
                        await asyncio.sleep(PODIUM_BLINK_OFF)
    except Exception as e:
        print(f"[BLE Error] {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python light_ble.py <MAC> <MODE> <R> <G> <B>")
        print("       python light_ble.py <MAC> PODIUM <R1> <G1> <B1> [<R2> <G2> <B2> <R3> <G3> <B3>]")
        sys.exit(1)

    mac = sys.argv[1]
    mode = sys.argv[2]

    if mode == "PODIUM":
        values = sys.argv[3:]
        if len(values) == 0 or len(values) % 3 != 0:
            print("Usage: python light_ble.py <MAC> PODIUM <R1> <G1> <B1> [<R2> <G2> <B2> ...]")
            sys.exit(1)
        colors = [
            (int(values[i]), int(values[i + 1]), int(values[i + 2]))
            for i in range(0, len(values), 3)
        ]
        try:
            asyncio.run(run_podium(mac, colors))
        except KeyboardInterrupt:
            print("[BLE] PODIUM CELEBRATION stopped")
    else:
        if len(sys.argv) != 6:
            print("Usage: python light_ble.py <MAC> <MODE> <R> <G> <B>")
            sys.exit(1)
        r_val = int(sys.argv[3])
        g_val = int(sys.argv[4])
        b_val = int(sys.argv[5])
        asyncio.run(run_sequence(mac, mode, r_val, g_val, b_val))