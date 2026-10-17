#!/usr/bin/env python3
"""Click at screen pixel (x,y) in the win-ep-1 guest (absolute USB tablet + QMP).

The move and the button events are sent as SEPARATE QMP calls with a delay, so
the press happens at the new pointer position (a single batched call can apply
the button at the pre-move position).

Usage: python3 click.py 715 281
"""
import subprocess
import sys
import time

W, H = 1280, 800


def qmp(events):
    cmd = '{"execute":"input-send-event","arguments":{"events":%s}}' % events
    r = subprocess.run(
        ["sg", "libvirt", "-c",
         f"virsh -c qemu:///system qemu-monitor-command win-ep-1 '{cmd}'"],
        capture_output=True, text=True)
    if r.returncode != 0 or '"error"' in r.stdout:
        sys.exit(f"QMP error: {r.stdout} {r.stderr}")


def main():
    x, y = int(sys.argv[1]), int(sys.argv[2])
    xa, ya = round(x * 32767 / W), round(y * 32767 / H)
    qmp(f'[{{"type":"abs","data":{{"axis":"x","value":{xa}}}}},'
        f'{{"type":"abs","data":{{"axis":"y","value":{ya}}}}}]')
    time.sleep(0.35)
    qmp('[{"type":"btn","data":{"down":true,"button":"left"}}]')
    time.sleep(0.15)
    qmp('[{"type":"btn","data":{"down":false,"button":"left"}}]')
    time.sleep(0.25)
    print(f"clicked ({x},{y}) -> abs ({xa},{ya})")


if __name__ == "__main__":
    main()
