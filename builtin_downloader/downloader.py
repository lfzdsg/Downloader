#!/usr/bin/env python3
"""
Direct-link downloader with progress display and resume support.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import ProxyHandler, Request, build_opener, urlopen


CHUNK_SIZE = 1024 * 256
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)
DIRECT_OPENER = build_opener(ProxyHandler({}))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download a file from a direct URL.",
    )
    parser.add_argument("url", help="Direct download URL")
    parser.add_argument(
        "-o",
        "--output",
        help="Output file path. Defaults to filename from URL or response headers.",
    )
    parser.add_argument(
        "-d",
        "--dir",
        default="downloads",
        help="Output directory when --output is not provided. Default: downloads",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Start from scratch instead of resuming an existing partial file.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite an existing complete file.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30,
        help="Network timeout in seconds. Default: 30",
    )
    return parser.parse_args()


def filename_from_content_disposition(value: str | None) -> str | None:
    if not value:
        return None

    # RFC 5987 style: filename*=UTF-8''file.zip
    match = re.search(r"filename\*=([^']*)''([^;]+)", value, flags=re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(2).strip().strip('"')))

    match = re.search(r'filename="?([^";]+)"?', value, flags=re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(1).strip()))

    return None


def filename_from_url(url: str) -> str:
    path = unquote(urlparse(url).path)
    name = Path(path).name
    return sanitize_filename(name) if name else "download.bin"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return cleaned or "download.bin"


def build_request(url: str, start: int = 0) -> Request:
    headers = {
        "User-Agent": BROWSER_USER_AGENT,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Connection": "close",
    }
    if start > 0:
        headers["Range"] = f"bytes={start}-"
    return Request(url, headers=headers)


def candidate_urls(url: str) -> list[str]:
    parsed = urlparse(url)
    urls = [url]
    if parsed.scheme == "http":
        upgraded = parsed._replace(scheme="https").geturl()
        if upgraded not in urls:
            urls.append(upgraded)
    return urls


def open_url(url: str, timeout: float, start: int = 0):
    last_error: Exception | None = None
    for candidate in candidate_urls(url):
        for opener in (None, DIRECT_OPENER):
            try:
                req = build_request(candidate, start)
                response = (
                    urlopen(req, timeout=timeout)
                    if opener is None
                    else opener.open(req, timeout=timeout)
                )
                response.effective_url = candidate
                return response
            except HTTPError as exc:
                last_error = exc
                if exc.code not in {403, 404, 429, 500, 502, 503, 504}:
                    break
            except (URLError, TimeoutError, OSError) as exc:
                last_error = exc

    if last_error:
        raise last_error
    raise RuntimeError("No usable download URL")


def choose_output_path(args: argparse.Namespace) -> Path:
    if args.output:
        return Path(args.output).expanduser()

    Path(args.dir).mkdir(parents=True, exist_ok=True)

    try:
        with open_url(args.url, args.timeout) as response:
            header_name = filename_from_content_disposition(
                response.headers.get("Content-Disposition")
            )
    except (HTTPError, URLError, TimeoutError, OSError):
        header_name = None

    return Path(args.dir) / (header_name or filename_from_url(args.url))


def format_bytes(size: int | float | None) -> str:
    if size is None:
        return "unknown"
    units: Iterable[str] = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} TB"


def print_progress(downloaded: int, total: int | None, started_at: float) -> None:
    elapsed = max(time.monotonic() - started_at, 0.001)
    speed = downloaded / elapsed

    if total:
        percent = min(downloaded / total, 1) * 100
        bar_width = 28
        filled = int(bar_width * percent / 100)
        bar = "#" * filled + "-" * (bar_width - filled)
        line = (
            f"\r[{bar}] {percent:6.2f}% "
            f"{format_bytes(downloaded)}/{format_bytes(total)} "
            f"{format_bytes(speed)}/s"
        )
    else:
        line = f"\rDownloaded {format_bytes(downloaded)} at {format_bytes(speed)}/s"

    sys.stdout.write(line)
    sys.stdout.flush()


def download(url: str, output: Path, timeout: float, resume: bool, overwrite: bool) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    if output.exists() and overwrite:
        output.unlink()

    start = output.stat().st_size if output.exists() and resume else 0
    mode = "ab" if start else "wb"

    try:
        response = open_url(url, timeout, start=start)
        status = getattr(response, "status", None)
        if start and status != 206:
            print("Server does not support resume; restarting download.")
            response.close()
            start = 0
            mode = "wb"
            response = open_url(url, timeout)

        with response:
            content_length = response.headers.get("Content-Length")
            remaining = (
                int(content_length)
                if content_length and content_length.isdigit()
                else None
            )
            total = start + remaining if remaining is not None else None

            if output.exists() and not start and not overwrite and output.stat().st_size > 0:
                raise RuntimeError(
                    f"{output} already exists. Use --overwrite or keep resume enabled."
                )

            downloaded = start
            started_at = time.monotonic()

            with output.open(mode) as file:
                while True:
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    file.write(chunk)
                    downloaded += len(chunk)
                    print_progress(downloaded, total, started_at)
    except HTTPError as exc:
        raise RuntimeError(f"HTTP error {exc.code}: {exc.reason}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Failed to download URL: {exc}") from exc

    sys.stdout.write("\n")


def main() -> int:
    args = parse_args()
    output = choose_output_path(args)

    try:
        download(
            url=args.url,
            output=output,
            timeout=args.timeout,
            resume=not args.no_resume,
            overwrite=args.overwrite,
        )
    except KeyboardInterrupt:
        print("\nDownload interrupted. Run the command again to resume.")
        return 130
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Saved to: {output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
