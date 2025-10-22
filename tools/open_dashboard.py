#!/usr/bin/env python3
"""Open CloudWatch dashboard in browser."""

import argparse
import webbrowser
import sys


def open_dashboard(environment: str, region: str = "us-east-1") -> None:
    """Open CloudWatch dashboard in default browser."""

    dashboard_name = f"AppointmentAI-{environment.capitalize()}-Dashboard"

    url = (
        f"https://console.aws.amazon.com/cloudwatch/home"
        f"?region={region}#dashboards:name={dashboard_name}"
    )

    print(f"Opening dashboard: {dashboard_name}")
    print(f"URL: {url}")

    try:
        webbrowser.open(url)
        print("✓ Dashboard opened in browser")
    except Exception as e:
        print(f"✗ Error opening browser: {e}")
        print(f"Please open manually: {url}")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Open CloudWatch dashboard")
    parser.add_argument(
        "--environment",
        default="dev",
        choices=["dev", "prod"],
        help="Environment (default: dev)",
    )
    parser.add_argument(
        "--region",
        default="us-east-1",
        help="AWS region (default: us-east-1)",
    )

    args = parser.parse_args()
    open_dashboard(args.environment, args.region)


if __name__ == "__main__":
    main()
