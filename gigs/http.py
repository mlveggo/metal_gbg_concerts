import json, time, urllib.parse, urllib.request, urllib.robotparser

UA = "metal_gbg_concerts/0.1 (+https://github.com/mlveggo/metal_gbg_concerts)"


def get_text(url, params=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def get_json(url, params=None, pause=0.0):
    time.sleep(pause)
    return json.loads(get_text(url, params))


def allowed(url):
    """Honour robots.txt. A missing file allows, any other failure refuses."""
    parts = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(get_text(f"{parts.scheme}://{parts.netloc}/robots.txt").splitlines())
    except urllib.error.HTTPError as e:
        return e.code == 404
    except OSError:
        return False
    return rp.can_fetch(UA, url)
