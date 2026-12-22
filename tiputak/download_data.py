"""Download the UCI SMS Spam Collection into data/raw."""

import hashlib
import io
import urllib.request
import zipfile

from tiputak.data import RAW_FILE

URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
EXPECTED_SHA256 = "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3"


def main() -> None:
    if RAW_FILE.exists():
        print(f"Already downloaded: {RAW_FILE}")
        return

    with urllib.request.urlopen(URL, timeout=60) as response:
        content = response.read()

    # A fingerprint check: stop if the file differs from the one we studied.
    if hashlib.sha256(content).hexdigest() != EXPECTED_SHA256:
        raise SystemExit("The downloaded file has changed. Stopping to be safe.")

    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        messages = archive.read("SMSSpamCollection")

    RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    RAW_FILE.write_bytes(messages)
    print(f"Saved to {RAW_FILE}")


if __name__ == "__main__":
    main()
