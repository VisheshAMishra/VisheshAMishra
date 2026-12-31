"""Refresh the Credly badge section of the profile README (standard library only)."""
import html
import json
import re
import sys
import time
import urllib.request

USER = "vishesh-akhil-mishra.4d2ffa8d"
README = "Readme.md"
WIDTH = 100
# Section title and the text to look for in the badge issuer, in display order.
# Any other issuer gets its own section at the end.
GROUPS = [
    ("Altium", "altium"),
    ("Google Cloud", "google"),
    ("IBM", "ibm"),
    ("Microsoft", "microsoft"),
]
START, END = "<!--START_SECTION:badges-->", "<!--END_SECTION:badges-->"


def fetch_badges():
    url = f"https://www.credly.com/users/{USER}/badges.json"
    request = urllib.request.Request(
        url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)["data"]
        except Exception as error:
            if attempt == 2:
                sys.exit(f"Could not read Credly badges: {error}")
            time.sleep(2 ** attempt)


def render(badge):
    template = badge["badge_template"]
    name = html.escape(template["name"])
    # Some originals are served as downloads, which GitHub will not display.
    # Credly's resized copies are always served as images.
    image = template["image_url"].replace(
        "images.credly.com/images/", "images.credly.com/size/340x340/images/"
    )
    link = f"https://www.credly.com/badges/{badge['id']}"
    return (
        f'<a href="{link}" title="{name}">'
        f'<img src="{html.escape(image)}" width="{WIDTH}" alt="{name}" /></a>'
    )


def issuer_name(badge):
    issuer = badge.get("issuer") or {}
    for item in issuer.get("entities") or []:
        name = (item.get("entity") or {}).get("name")
        if name:
            return name
    return (issuer.get("summary") or "Other").removeprefix("issued by ")


def group_title(badge):
    name = issuer_name(badge)
    for title, keyword in GROUPS:
        if keyword in name.lower():
            return title
    return name


def update(text, badges):
    badges = sorted(badges, key=lambda b: b.get("issued_at_date") or "", reverse=True)
    sections = {title: [] for title, _ in GROUPS}
    for badge in badges:
        sections.setdefault(group_title(badge), []).append(render(badge))
    body = "\n\n".join(
        f"### {html.escape(title)}\n\n{' '.join(items)}"
        for title, items in sections.items()
        if items
    )
    block = f"{START}\n{body}\n{END}"
    new, count = re.subn(
        re.escape(START) + ".*?" + re.escape(END), lambda _: block, text, flags=re.S
    )
    if count != 1:
        sys.exit("Badge markers not found exactly once in the README.")
    return new


if __name__ == "__main__":
    earned = fetch_badges()
    if not earned:
        sys.exit("Credly returned no badges; README left unchanged.")
    with open(README, encoding="utf-8", newline="") as f:
        old = f.read()
    with open(README, "w", encoding="utf-8", newline="") as f:
        f.write(update(old, earned))
    print(f"Rendered {len(earned)} badges.")
