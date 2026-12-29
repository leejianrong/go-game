"""Run the Zensical preview and release its port when interrupted."""

import multiprocessing
import signal


def serve() -> None:
    from zensical.main import cli

    # The parent handles Ctrl+C even while Zensical is running native code.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    cli(["serve", "--dev-addr", "127.0.0.1:0"])


def main() -> int:
    signal.signal(signal.SIGINT, signal.default_int_handler)
    preview = multiprocessing.Process(target=serve)
    preview.start()
    try:
        while preview.is_alive():
            preview.join(timeout=0.2)
    except KeyboardInterrupt:
        preview.terminate()
        preview.join()
        return 0
    return preview.exitcode


if __name__ == "__main__":
    raise SystemExit(main())
