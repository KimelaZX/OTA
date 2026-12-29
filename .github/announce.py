#!/usr/bin/env python3
"""Announces new builds in the Telegram channel. Pass --test builds/<device>.json for a test post."""
import base64, html, json, os, re, subprocess, sys, textwrap, urllib.error, urllib.request, uuid
from datetime import datetime, timezone
from io import BytesIO

from PIL import Image

LOGO = "https://raw.githubusercontent.com/Synkaeon/.github/main/profile/Banner.svg"
CHAT = "https://t.me/SynkaeonChat"
SAMPLE = {"oem": "Test", "device": "Test device", "version": "1.0", "size": 2 << 30, "timestamp": 1798459200,
          "filename": "Synkaeon-17.0-20261228-test-1.0-Official.zip", "download": CHAT, "maintainer": "Test"}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def load(text):
    return (json.loads(text).get("response") or [None])[0]


def with_device(b, codename):
    """Adds the maintainer and device details, which both branches read from cnb."""
    try:
        device = load(git("show", f"origin/cnb:devices/{codename}.json"))
    except subprocess.CalledProcessError:
        device = None
    if not device:
        sys.exit(f"Add devices/{codename}.json to the cnb branch first")
    return {**b, **device}


def banner(b, codename):
    """Draws the logo, the device picture and its name."""
    logo = urllib.request.urlopen(LOGO, timeout=30).read().decode()
    defs = re.search(r"<defs>.*?</defs>", logo, re.S).group()
    paths = "".join(re.findall(r"<path .*?/>", logo, re.S))
    phone, left = "", 640
    file = f"images/{codename}.webp"
    if not os.path.exists(file):
        subprocess.run(["git", "checkout", "-q", "origin/cnb", "--", file], stderr=subprocess.DEVNULL)
    if os.path.exists(file):
        png = BytesIO()
        Image.open(file).convert("RGBA").save(png, "PNG")
        data = base64.b64encode(png.getvalue()).decode()
        phone = (f'<image x="70" y="80" width="440" height="560" href="data:image/png;base64,{data}"/>')
        left = 560
    anchor = "start" if phone else "middle"
    text, y = "", 370
    for line in textwrap.wrap(f'{b["oem"]} {b["device"]}', 24)[:3]:
        text += f'<text x="{left}" y="{y}" font-size="50" font-weight="700" fill="#F4F5FA">{html.escape(line)}</text>'
        y += 62
    for line in (codename, f'By {b["maintainer"]}' if b.get("maintainer") else ""):
        text += f'<text x="{left}" y="{y + 8}" font-size="32" fill="#9C92FF">{html.escape(line)}</text>'
        y += 46
    x = left if phone else 640 - 0.8 * 798 / 2
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720">{defs}
<rect width="1280" height="720" fill="#0A0A0F"/><g transform="translate({x} 170) scale(0.8)">{paths}</g>
{phone}<g font-family="Inter, Roboto, sans-serif" text-anchor="{anchor}">{text}</g></svg>'''
    return subprocess.run(["rsvg-convert"], input=svg.encode(), capture_output=True, check=True).stdout


def announce(path, b, branch, test):
    codename = os.path.basename(path)[:-5]
    b = with_device(b, codename)
    e = lambda key: html.escape(str(b.get(key) or ""))
    link = lambda key: b[key] if str(b.get(key) or "").startswith("http") else None
    android = (re.search(r"-(\d+)(\.\d+)?-", b["filename"]) or [0, ""])[1]
    date = datetime.fromtimestamp(int(b["timestamp"]), timezone.utc)
    apps = "does not include Google Apps" if branch.endswith("vanilla") else "includes Google Apps"
    tag = lambda s: "#" + re.sub(r"\W", "", s)
    caption = f'''{"<b>TEST, please ignore</b>" + chr(10) if test else ""}<b>#Synkaeon {e("version")} | {date:%Y/%m/%d}</b>
For {e("oem")} {e("device")}

<b>Android version:</b> {android}
<b>Synkaeon version:</b> {e("version")}
<b>Size:</b> {int(b["size"]) / 2**30:.2f} GB
<b>Filename:</b> {html.escape(b["filename"].removesuffix(".zip"))}

<b>Note:</b> This build {apps}

#Synkaeon #Android{android} {tag(b["oem"])} {tag(codename)}'''
    rows = [[{"text": "Download", "url": b["download"]}]]
    if os.path.exists(f"changelogs/{codename}.txt"):
        # Link this exact version, so that old posts keep their own changelog.
        sha = git("rev-parse", "HEAD").strip()
        rows[0].append({"text": "Changelog", "url": f"https://raw.githubusercontent.com/"
                        f"{os.environ['GITHUB_REPOSITORY']}/{sha}/changelogs/{codename}.txt"})
    if link("forum"):
        rows.append([{"text": "XDA thread", "url": b["forum"]}])
    if link("paypal"):
        rows.append([{"text": f'Support {b.get("maintainer") or "the maintainer"}', "url": b["paypal"]}])
    rows.append([{"text": "Join the chat", "url": CHAT}])
    fields = {"chat_id": os.environ["TELEGRAM_CHAT"], "caption": caption, "parse_mode": "HTML",
              "reply_markup": json.dumps({"inline_keyboard": rows})}
    edge = uuid.uuid4().hex
    body = b"".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                    for k, v in fields.items())
    body += (f'--{edge}\r\nContent-Disposition: form-data; name="photo"; filename="b.png"\r\n'
             'Content-Type: image/png\r\n\r\n').encode() + banner(b, codename) + f"\r\n--{edge}--\r\n".encode()
    api = os.environ.get("TELEGRAM_API", "https://api.telegram.org")
    request = urllib.request.Request(f'{api}/bot{os.environ["TELEGRAM_TOKEN"]}/sendPhoto', body,
                                     {"Content-Type": f"multipart/form-data; boundary={edge}"})
    try:
        urllib.request.urlopen(request, timeout=60).read()
    except urllib.error.HTTPError as error:
        sys.exit(f"Telegram refused {codename}: {error.read().decode()}")
    print("Posted", codename)


def main():
    branch = os.environ.get("GITHUB_REF_NAME", "cnb")
    if sys.argv[1:2] == ["--test"]:
        path = sys.argv[2]
        return announce(path, load(open(path).read()) or SAMPLE, branch, True)
    before = os.environ["BEFORE"]
    for path in git("diff", "--name-only", "--diff-filter=AM", before, "HEAD", "--", "builds/*.json").split():
        new = load(open(path).read())
        try:
            old = load(git("show", f"{before}:{path}"))
        except subprocess.CalledProcessError:
            old = None
        old = old or {}
        if new and not new.get("download"):
            print("No download link yet in", path)
        # Only a newer build counts, or one that just got its download link.
        elif new and (int(new["timestamp"]) > int(old.get("timestamp") or 0) or not old.get("download")):
            announce(path, new, branch, False)
        else:
            print("No new build in", path)


main()
