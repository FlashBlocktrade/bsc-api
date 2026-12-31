import os

import requests


def main():
    api_key = os.getenv("FLASH_BLOCK_API_KEY")
    if not api_key:
        raise SystemExit("Set FLASH_BLOCK_API_KEY")

    headers = {"Accept": "text/event-stream", "Authorization": f"Bearer {api_key}"}
    with requests.get(
        "https://bscbuilder.flashblock.trade/stream",
        headers=headers,
        stream=True,
        timeout=30,
        allow_redirects=False,
    ) as response:
        response.raise_for_status()
        # SSE events end with a blank line. Ignore keepalive comments.
        data = []
        response.raw.decode_content = True
        while raw := response.raw.readline():
            line = raw.rstrip(b"\r\n")
            if line.startswith(b"data:"):
                data.append(line[5:].lstrip())
            elif not line and data:
                print(b"\n".join(data).decode())
                break


if __name__ == "__main__":
    main()
