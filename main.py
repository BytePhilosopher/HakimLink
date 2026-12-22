"""HakimLink entry point.

    python main.py              # command-line app
    python main.py --web        # web app at http://127.0.0.1:5000 (needs Flask)
    python main.py --web --match-every 0   # web app without automatic matching
    python main.py --reset      # forget saved changes; start again from the sample data

Both apps share data/state.json (doctors, requests, bookings) and
data/users.json (accounts), so a request made in one shows up in the other.
"""

import argparse

from hakimlink import storage
from hakimlink.cli import run_cli


def main(argv=None):
    parser = argparse.ArgumentParser(description="HakimLink: find a licensed doctor near you.")
    parser.add_argument("--web", action="store_true", help="run the web interface")
    parser.add_argument("--port", type=int, default=5000, help="web port (default 5000)")
    parser.add_argument("--match-every", type=float, default=10, metavar="SECONDS",
                        help="web app: match waiting requests automatically every SECONDS "
                             "(default 10; 0 = only when an admin clicks)")
    parser.add_argument("--reset", action="store_true",
                        help="reset doctors and requests to the sample data first")
    args = parser.parse_args(argv)

    if args.reset:
        storage.reset_state()
        print("Saved state reset to the sample data (accounts kept).")

    if args.web:
        try:
            from hakimlink.web import create_app
        except ImportError:
            print("The web interface needs Flask: pip install -r requirements.txt")
            return 1
        app = create_app(auto_match_every=args.match_every)
        print(f"HakimLink is running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
        if args.match_every > 0:
            print(f"Requests are matched automatically every {args.match_every:g} s "
                  "(emergencies at once).")
        app.run(host="127.0.0.1", port=args.port, debug=False, threaded=False)
    else:
        run_cli(engine=storage.open_engine())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
