#!/usr/bin/env python3
"""
Generate a permanent YouTube OAuth2 refresh token using InstalledAppFlow.
Requires a client_secret.json file downloaded from Google Cloud Console (Desktop Application).
"""

import os
import sys
from pathlib import Path

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    print("Error: 'google-auth-oauthlib' is not installed.")
    print("Install dependencies with: pip install -r requirements.txt")
    sys.exit(1)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def find_client_secret(arg_path: str | None = None) -> Path | None:
    if arg_path:
        p = Path(arg_path)
        if p.exists():
            return p

    candidates = [
        Path("client_secret.json"),
        Path(__file__).resolve().parent.parent / "client_secret.json",
        Path("credentials.json"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def main() -> None:
    print("=" * 65)
    print(" YouTube OAuth2 Refresh Token Generator")
    print("=" * 65)

    arg_path = sys.argv[1] if len(sys.argv) > 1 else None
    secret_path = find_client_secret(arg_path)

    if not secret_path:
        print("\n[!] Error: client_secret.json was not found!\n")
        print("To generate your YouTube OAuth2 credentials:")
        print("1. Go to Google Cloud Console: https://console.cloud.google.com/")
        print("2. Create a new project or select an existing one.")
        print("3. Navigate to 'APIs & Services' > 'Library' and enable 'YouTube Data API v3'.")
        print("4. Configure 'OAuth consent screen' (External, add test user email if testing).")
        print("5. Go to 'Credentials' > 'Create Credentials' > 'OAuth client ID'.")
        print("6. Set Application type to 'Desktop app' (or 'Desktop application').")
        print("7. Download the JSON file and rename/save it as 'client_secret.json' in this folder.")
        print("\nThen run this script again:")
        print("  python scripts/get_youtube_refresh_token.py")
        sys.exit(1)

    print(f"Using client secrets file: {secret_path.resolve()}")
    print("Starting local authentication server...")
    print("A browser window will open asking you to sign in with your YouTube account.\n")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), scopes=SCOPES)
        # prompt="consent" and access_type="offline" ensure Google returns a permanent refresh token
        credentials = flow.run_local_server(
            port=0,
            authorization_prompt_message="Follow the link to authorize YouTube access: {url}",
            success_message="Authorization complete! You may close this browser tab.",
            prompt="consent",
            access_type="offline",
        )
    except Exception as exc:
        print(f"\n[!] Authorization failed: {exc}")
        sys.exit(1)

    refresh_token = credentials.refresh_token
    client_id = credentials.client_id
    client_secret = credentials.client_secret

    print("\n" + "=" * 65)
    print(" SUCCESS! OAuth2 Credentials Retrieved")
    print("=" * 65)
    print(f"\nYOUTUBE_CLIENT_ID={client_id}")
    print(f"YOUTUBE_CLIENT_SECRET={client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN={refresh_token}")
    print("\n" + "-" * 65)

    if not refresh_token:
        print("[!] WARNING: Google did not return a refresh token.")
        print("This usually happens if consent was previously granted without prompt=consent.")
        print("Go to https://myaccount.google.com/permissions, revoke access for your app, and retry.")
    else:
        print("Next steps:")
        print("1. Copy these 3 values into your local .env file.")
        print("2. Add them as GitHub Actions Repository Secrets (Settings > Secrets and variables > Actions):")
        print("   - YOUTUBE_CLIENT_ID")
        print("   - YOUTUBE_CLIENT_SECRET")
        print("   - YOUTUBE_REFRESH_TOKEN")


if __name__ == "__main__":
    main()

