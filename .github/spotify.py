"""Replace only the three artist links. Credentials stay in the runner environment."""
import html
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def top_artists():
    fields = dict(grant_type="refresh_token", client_id=os.environ["SPOTIFY_CLIENT_ID"],
                  refresh_token=os.environ["SPOTIFY_REFRESH_TOKEN"])
    with urlopen("https://accounts.spotify.com/api/token", urlencode(fields).encode(), timeout=20) as response:
        access = json.load(response)["access_token"]
    req = Request("https://api.spotify.com/v1/me/top/artists?time_range=short_term&limit=3",
                  headers={"Authorization": "Bearer " + access})
    with urlopen(req, timeout=20) as response:
        return json.load(response)["items"]


def artist_link(artist):
    key = artist["id"]
    name = html.escape(artist["name"].strip())
    if not re.fullmatch(r"[a-zA-Z0-9]{22}", key) or not name:
        raise ValueError("Invalid artist metadata")
    images = [im for im in artist["images"] if re.fullmatch(
        r"https://(?:i\.scdn\.co|[a-z0-9-]+\.spotifycdn\.com)/image/[a-zA-Z0-9_-]+", im["url"])]
    if not images:
        raise ValueError("No usable Spotify image")
    url = min(images, key=lambda im: abs((im.get("width") or 0)-160))["url"]
    return (f'<li><a href="https://open.spotify.com/artist/{key}" aria-label="{name} on Spotify">'
            f'<img src="{url}" alt="{name}" width="46" height="46" referrerpolicy="no-referrer">'
            f'<span aria-hidden="true">{name}</span></a></li>')


def render(page, artists):
    if len(artists) != 3 or len({a["id"] for a in artists}) != 3:
        raise ValueError("Expected three different artists")
    links = "\n".join(map(artist_link, artists))
    tag = '<ol class="artists" aria-label="Top three artists on Spotify">'
    if page.count(tag) != 1:
        raise ValueError("Artist row missing or ambiguous")
    head, body = page.split(tag)
    old, tail = body.split("</ol>", 1)
    if old.count("<li>") != 3 or "</div>" in old:
        raise ValueError("Unexpected artist markup")
    return head + tag + "\n" + links + "\n</ol>" + tail


if __name__ == "__main__":
    path = Path("index.html")
    path.write_text(render(path.read_text(), top_artists()))
