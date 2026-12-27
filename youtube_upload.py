#!/usr/bin/env python3
"""Upload a finished PlainBytes Short straight to YouTube with the YouTube Data API (replaces the Zapier hand-off).

Uses Lukas's own Google Cloud project. Credentials come from environment variables on the cloud environment
(never from the repo, which is public):
    YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Optional: YT_EXPECTED_CHANNEL (default "PlainBytes"): the upload is refused if the token belongs to another channel.

Default privacy is public (YouTube's docs, Dec 2026, say unverified projects are no longer locked to private).
If YouTube still returns a different privacy than asked, the script prints a WARNING: then Lukas publishes in Studio.

Usage:
    python3 youtube_upload.py final.mp4 PlainBytes_<slug>_upload.txt [--privacy public|unlisted|private] [--dry-run]
    python3 youtube_upload.py --check          # verify credentials + channel, no upload
Title = the line marked RECOMMENDED in the TITLE block (else option 1); description = DESCRIPTION block,
plus affiliate links for the items in an optional GEAR block and a Sources list from the SOURCES block; tags = TAGS block. Prints VIDEO_ID=<id> on success.
Only depends on `requests`.
"""
import argparse, json, os, re, sys, time
import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
CATEGORY_SCI_TECH = "28"
SCOPES = ""


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def access_token():
    need = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        die(f"missing environment variables: {', '.join(missing)} (see YOUTUBE_SETUP.md)", 2)
    r = requests.post(TOKEN_URL, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    if r.status_code != 200:
        hint = ""
        if "invalid_grant" in r.text:
            hint = (" The refresh token was revoked or expired. If the OAuth consent screen is still in"
                    " 'Testing', tokens die after 7 days: publish the app (YOUTUBE_SETUP.md step 3) and make a new token.")
        die(f"token refresh failed ({r.status_code}): {r.text[:300]}.{hint}", 3)
    global SCOPES
    SCOPES = r.json().get("scope", "")
    return r.json()["access_token"]


def check_channel(tok):
    r = requests.get(f"{API}/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    if r.status_code != 200:
        die(f"channel lookup failed ({r.status_code}): {r.text[:300]}", 4)
    items = r.json().get("items", [])
    if not items:
        die("this Google account has no YouTube channel", 4)
    title, cid = items[0]["snippet"]["title"], items[0]["id"]
    want = os.environ.get("YT_EXPECTED_CHANNEL", "PlainBytes")
    if want.lower() not in title.lower():
        die(f"token belongs to channel '{title}' ({cid}), expected '{want}'. Refusing to upload.", 5)
    return title, cid


def can_manage():
    """True if the login may edit the channel (scope youtube.force-ssl), not only upload."""
    return any(x.endswith(("/auth/youtube", "/auth/youtube.force-ssl")) for x in SCOPES.split())


def set_trailer(tok, vid):
    """Show this long video at the top of the channel page, where viewers land when they tap the name in a Short."""
    h = {"Authorization": f"Bearer {tok}"}
    r = requests.get(f"{API}/channels", params={"part": "brandingSettings", "mine": "true"}, headers=h, timeout=30)
    if not r.ok:
        print(f"WARNING: trailer not set ({r.status_code}): {r.text[:300]}"); return False
    ch = r.json()["items"][0]
    settings = ch["brandingSettings"]                 # the update replaces this whole part, so send back what is there
    settings.setdefault("channel", {})["unsubscribedTrailer"] = vid
    r = requests.put(f"{API}/channels", params={"part": "brandingSettings"}, headers=h, timeout=30,
                     json={"id": ch["id"], "brandingSettings": settings})
    print(f"channel trailer set to {vid}" if r.ok else f"WARNING: trailer not set ({r.status_code}): {r.text[:300]}")
    return r.ok


def sync_trailer(tok):
    """Make the newest public long video (over 3 minutes) the channel trailer. Run by .github/workflows/channel-trailer.yml."""
    h = {"Authorization": f"Bearer {tok}"}
    c = requests.get(f"{API}/channels", params={"part": "contentDetails,brandingSettings", "mine": "true"}, headers=h, timeout=30)
    if not c.ok:
        print(f"WARNING: channel not read ({c.status_code}): {c.text[:300]}"); return False
    ch = c.json()["items"][0]
    p = requests.get(f"{API}/playlistItems", headers=h, timeout=30, params={
        "part": "contentDetails", "maxResults": 50, "playlistId": ch["contentDetails"]["relatedPlaylists"]["uploads"]})
    ids = [i["contentDetails"]["videoId"] for i in p.json().get("items", [])] if p.ok else []
    v = requests.get(f"{API}/videos", params={"part": "contentDetails,status,snippet", "id": ",".join(ids)}, headers=h, timeout=30)
    if not (ids and v.ok):
        print(f"WARNING: uploads not read ({p.status_code}, {v.status_code})"); return False
    def seconds(d):
        n = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", d or "")
        return sum(int(x or 0) * k for x, k in zip(n.groups(), (3600, 60, 1))) if n else 0
    longs = [i for i in v.json()["items"] if i["status"]["privacyStatus"] == "public" and seconds(i["contentDetails"].get("duration")) > 180]
    if not longs:
        print("no public long video found"); return True
    new = max(longs, key=lambda i: i["snippet"]["publishedAt"])["id"]
    if ch["brandingSettings"]["channel"].get("unsubscribedTrailer") == new:
        print(f"channel trailer is already the newest long video, {new}"); return True
    return set_trailer(tok, new)


def reschedule(tok, vid, when):
    """Move a still-private scheduled video to another UTC time."""
    r = requests.put(f"{API}/videos", params={"part": "status"}, headers={"Authorization": f"Bearer {tok}"}, timeout=30,
                     json={"id": vid, "status": {"privacyStatus": "private", "publishAt": when, "selfDeclaredMadeForKids": False,
                                                 "containsSyntheticMedia": True, "embeddable": True}})
    print(f"rescheduled: {vid} {r.json()['status'].get('publishAt')}" if r.ok else f"WARNING: not rescheduled {vid} ({r.status_code}): {r.text[:300]}")
    return r.ok


def update_text(tok, vid, path):
    """Rewrite title, description and tags of an uploaded video. Its schedule and visibility are not touched."""
    title, desc, tags = parse_upload_file(path)
    r = requests.put(f"{API}/videos", params={"part": "snippet"}, headers={"Authorization": f"Bearer {tok}"}, timeout=30,
                     json={"id": vid, "snippet": {"title": title, "description": desc, "tags": tags, "categoryId": CATEGORY_SCI_TECH,
                                                  "defaultLanguage": "en", "defaultAudioLanguage": "en"}})
    print(f"text updated: {vid}" if r.ok else f"WARNING: text not updated for {vid} ({r.status_code}): {r.text[:300]}")
    return r.ok


def show(tok, vids):
    """Print what YouTube has stored: schedule and first description line per video, and the channel trailer.
    The AI disclosure is sent on upload, but videos.list never returns it."""
    h = {"Authorization": f"Bearer {tok}"}
    v = requests.get(f"{API}/videos", params={"part": "snippet,status", "id": ",".join(vids)}, headers=h, timeout=30)
    c = requests.get(f"{API}/channels", params={"part": "brandingSettings", "mine": "true"}, headers=h, timeout=30)
    if not (v.ok and c.ok):
        print(f"WARNING: could not read back ({v.status_code}, {c.status_code})"); return False
    for i in v.json()["items"]:
        print("stored:", i["id"], i["status"]["privacyStatus"], i["status"].get("publishAt", "-"),
              "|", i["snippet"]["title"], "|", i["snippet"]["description"].split("\n")[0][:70])
    print("stored: channel trailer", c.json()["items"][0]["brandingSettings"]["channel"].get("unsubscribedTrailer"))
    return True


def manage(tok, path):
    """Follow a small to-do file: "trailer VIDEO", "text VIDEO file.txt", "subtitles VIDEO file.srt",
    "time VIDEO 2026-12-28T16:00:00Z", "sync-trailer" or "show VIDEO..." per line."""
    if not can_manage():
        die("this login can only upload. Redo the login with the youtube.force-ssl scope (YOUTUBE_SETUP.md)", 8)
    ok = True
    for f in (l.split() for l in open(path, encoding="utf-8") if l.strip()):
        ok &= {"trailer": lambda: set_trailer(tok, f[1]), "text": lambda: update_text(tok, f[1], f[2]), "time": lambda: reschedule(tok, f[1], f[2]),
               "sync-trailer": lambda: sync_trailer(tok), "show": lambda: show(tok, f[1:]),
               "subtitles": lambda: add_extras(tok, f[1], None, f[2])}[f[0]]()
    if not ok:
        sys.exit(9)


LINKS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "affiliate_links.json")
AD_LABEL = "Advertisement: this description has affiliate links. If you buy through them, PlainBytes earns a commission."


def affiliate_block(gear, path=None):
    """Turn a GEAR block (one key from affiliate_links.json per line) into text. Items without a link are skipped,
    so a video goes up without any ad text until links exist. A bad links file must never stop an upload."""
    keys = [k.strip() for k in gear.splitlines() if k.strip()]
    if not keys:
        return ""
    try:
        with open(path or LINKS_FILE, encoding="utf-8") as f:
            items = json.load(f)["items"]
        rows = []
        for k in keys:
            url = items.get(k, {}).get("url", "").strip()
            if k not in items:
                print(f"WARNING: unknown GEAR item '{k}' skipped", file=sys.stderr)
            elif url.startswith("https://"):
                rows.append(f"{items[k]['label']}: {url}")
            elif url:
                print(f"WARNING: GEAR item '{k}' skipped, its link must start with https://", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"WARNING: affiliate links left out ({e!r})", file=sys.stderr)
        return ""
    return "Gear that fits this video (affiliate links):\n" + "\n".join(rows) if rows else ""


def parse_upload_file(path):
    text = open(path, encoding="utf-8").read()
    blocks, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^=+\s*(.+?)\s*=+\s*$", line)
        if m:
            cur = m.group(1).upper(); blocks[cur] = []
        elif cur:
            blocks[cur].append(line)
    get = lambda key: next(("\n".join(v).strip() for k, v in blocks.items() if k.startswith(key)), "")
    titles = [l for l in get("TITLE").splitlines() if l.strip()]
    if not titles:
        die(f"no TITLE block in {path}")
    pick = next((l for l in titles if "RECOMMENDED" in l.upper()), titles[0])
    title = re.sub(r"\s*<-.*$", "", re.sub(r"^\s*\d+[.)]\s*", "", pick)).strip()
    desc = get("DESCRIPTION")
    gear = affiliate_block(get("GEAR"))
    if desc and gear:   # Danish rules: the ad label comes first, in words like "Advertisement" ("Ad" is not enough)
        desc = f"{AD_LABEL}\n\n{desc}\n\n{gear}"
    sources = [l.strip() for l in get("SOURCES").splitlines() if l.strip().startswith("http")]
    if sources:
        desc += "\n\nSources:\n" + "\n".join(sources)
    tags = [t.strip() for t in get("TAGS").replace("\n", ",").split(",") if t.strip()]
    # YouTube limits: title 100 chars, description 5000 bytes, tags 500 chars total
    out, total = [], 0
    for t in tags:
        cost = len(t) + (2 if " " in t else 0) + (1 if out else 0)
        if total + cost > 480: break
        out.append(t); total += cost
    if not desc:
        die(f"no DESCRIPTION block in {path}")
    return title[:100], desc.encode("utf-8")[:4900].decode("utf-8", "ignore"), out


def upload(tok, mp4, title, desc, tags, privacy, publish_at=None):
    body = {
        "snippet": {"title": title, "description": desc, "tags": tags,
                    "categoryId": CATEGORY_SCI_TECH, "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True, "embeddable": True},
    }
    if publish_at:  # YouTube only accepts a publish time on a private video, and makes it public then
        body["status"].update(privacyStatus="private", publishAt=publish_at)
    size = os.path.getsize(mp4)
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
    r = requests.post(UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers=h, data=json.dumps(body), timeout=60)
    if r.status_code != 200 or "Location" not in r.headers:
        die(f"could not start upload ({r.status_code}): {r.text[:500]}", 6)
    url = r.headers["Location"]
    with open(mp4, "rb") as f:
        data = f.read()
    for attempt in range(4):
        try:
            r = requests.put(url, data=data, headers={"Authorization": f"Bearer {tok}",
                                                      "Content-Type": "video/mp4"}, timeout=600)
        except requests.RequestException as e:
            r = None; err = str(e)
        if r is not None and r.status_code in (200, 201):
            return r.json()
        if r is not None and r.status_code not in (500, 502, 503, 504):
            die(f"upload failed ({r.status_code}): {r.text[:500]}", 7)
        time.sleep(5 * (attempt + 1))
    die(f"upload failed after retries: {r.text[:300] if r is not None else err}", 7)


def add_extras(tok, vid, thumbnail, subtitles):
    """Optional thumbnail and English subtitles. The video is already up, so a refusal is only a warning."""
    h = {"Authorization": f"Bearer {tok}"}
    ok = True
    if thumbnail:
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": vid},
                          headers={**h, "Content-Type": "image/jpeg"}, data=open(thumbnail, "rb").read(), timeout=120)
        ok = r.ok
        print("thumbnail set" if r.ok else f"WARNING: thumbnail not set ({r.status_code}): {r.text[:300]}")
    if subtitles:
        meta = json.dumps({"snippet": {"videoId": vid, "language": "en", "name": "", "isDraft": False}})
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/captions",
                          params={"part": "snippet", "uploadType": "multipart"}, headers=h, timeout=120,
                          files={"metadata": (None, meta, "application/json; charset=UTF-8"),
                                 "media": ("subtitles.srt", open(subtitles, "rb"), "application/octet-stream")})
        ok &= r.ok
        print("subtitles added" if r.ok else f"WARNING: subtitles not added ({r.status_code}): {r.text[:300]}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?")
    ap.add_argument("upload_txt", nargs="?")
    ap.add_argument("--privacy", default="public", choices=["private", "unlisted", "public"])
    ap.add_argument("--thumbnail", help="JPEG to set as the custom thumbnail")
    ap.add_argument("--subtitles", help="English .srt file to add")
    ap.add_argument("--publish-at", help="schedule: UTC time such as 2026-12-28T16:00:00Z")
    ap.add_argument("--long", action="store_true", help="a long video: print a watch link instead of a Shorts link")
    ap.add_argument("--dry-run", action="store_true", help="parse metadata only; no network")
    ap.add_argument("--check", action="store_true", help="verify credentials and channel only")
    ap.add_argument("--manage", metavar="FILE", help="change videos that are already up: see manage()")
    a = ap.parse_args()
    if a.check:
        tok = access_token(); title, cid = check_channel(tok)
        r = requests.get(f"{API}/channels", params={"part": "snippet", "mine": "true"}, headers={"Authorization": f"Bearer {tok}"}, timeout=30)
        print(f"OK: credentials work, channel '{title}' ({cid}), handle {r.json()['items'][0]['snippet'].get('customUrl')}")
        print("login may manage the channel" if can_manage() else "login may only upload (no trailer, subtitles or text changes)"); return
    if a.manage:
        tok = access_token(); check_channel(tok); manage(tok, a.manage); return
    if not (a.video and a.upload_txt):
        ap.error("give VIDEO and UPLOAD_TXT")
    if not os.path.isfile(a.video):
        die(f"no such video: {a.video}")
    title, desc, tags = parse_upload_file(a.upload_txt)
    if a.dry_run:
        print(json.dumps({"title": title, "description": desc, "tags": tags}, indent=2, ensure_ascii=False)); return
    tok = access_token()
    ch, _ = check_channel(tok)
    res = upload(tok, a.video, title, desc, tags, a.privacy, a.publish_at)
    vid = res["id"]; status = res.get("status", {}).get("privacyStatus")
    link = f"https://www.youtube.com/watch?v={vid}" if a.long else f"https://youtube.com/shorts/{vid}"
    print(f"uploaded to {ch}: {link} (privacy: {status}{', goes public ' + a.publish_at if a.publish_at else ''})")
    if status and status != a.privacy and not a.publish_at:
        print(f"WARNING: asked for {a.privacy} but YouTube set {status} (project may be locked to private"
              " until the API compliance audit; publish it in Studio)")
    print(f"Studio: https://studio.youtube.com/video/{vid}/edit")
    print(f"VIDEO_ID={vid}")
    add_extras(tok, vid, a.thumbnail, a.subtitles)
    if a.long and status == "public":
        set_trailer(tok, vid) if can_manage() else print("WARNING: trailer not set: this login can only upload (YOUTUBE_SETUP.md)")


if __name__ == "__main__":
    main()
