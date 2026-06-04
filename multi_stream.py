# -*- coding: UTF-8 -*-
#
# 5 RTSP streams from videotestsrc, each with a different test pattern.
# Useful for verifying the RTSP server and client pipelines without a camera.
#
# Usage:
#   python multi_stream.py

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstRtspServer", "1.0")
from gi.repository import Gst, GLib, GstRtspServer
import socket

PORT = "8080"

# videotestsrc pattern values: 0=smpte, 1=snow, 18=ball, 19=smpte75, 24=checkers-8
STREAMS = [
    {"path": "/stream/1", "width": 1280, "height": 720,  "bitrate": 4000, "pattern": 0,  "label": "smpte"},
    {"path": "/stream/2", "width": 1280, "height": 720,  "bitrate": 4000, "pattern": 1,  "label": "snow"},
    {"path": "/stream/3", "width": 1280, "height": 720,  "bitrate": 4000, "pattern": 18, "label": "ball"},
    {"path": "/stream/4", "width": 1280, "height": 720,  "bitrate": 4000, "pattern": 19, "label": "smpte75"},
    {"path": "/stream/5", "width": 1280, "height": 720,  "bitrate": 4000, "pattern": 24, "label": "checkers"},
]


def get_local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 1))
            return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"


def build_rtsp_server():
    server = GstRtspServer.RTSPServer()
    server.set_service(PORT)
    mounts = server.get_mount_points()

    for s in STREAMS:
        factory = GstRtspServer.RTSPMediaFactory()
        factory.set_launch(
            f"videotestsrc is-live=true pattern={s['pattern']} ! "
            f"video/x-raw,width={s['width']},height={s['height']},framerate=30/1 ! "
            "videoconvert ! video/x-raw,format=I420 ! "
            f"x264enc tune=zerolatency speed-preset=ultrafast bitrate={s['bitrate']} "
            "key-int-max=30 bframes=0 ! "
            "h264parse config-interval=1 ! "
            "rtph264pay name=pay0 pt=96 config-interval=1"
        )
        factory.set_shared(False)
        factory.set_suspend_mode(GstRtspServer.RTSPSuspendMode.NONE)
        factory.set_latency(0)
        mounts.add_factory(s["path"], factory)

    return server


def print_urls(host):
    print(f"\nRTSP test streams (IP: {host}):")
    for s in STREAMS:
        print(f"  [{s['label']:10s}]  rtsp://{host}:{PORT}{s['path']}")


def main():
    Gst.init(None)

    current_ip = [get_local_ip()]

    server = build_rtsp_server()
    if server.attach(None) == 0:
        raise RuntimeError(f"Failed to bind RTSP server on 0.0.0.0:{PORT}")

    print_urls(current_ip[0])
    print("Press Ctrl+C to stop.")

    def check_ip():
        new_ip = get_local_ip()
        if new_ip != current_ip[0]:
            current_ip[0] = new_ip
            print(f"\n[IP changed] Updated addresses:")
            print_urls(new_ip)
        return True  # keep timer alive

    GLib.timeout_add_seconds(5, check_ip)

    loop = GLib.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
