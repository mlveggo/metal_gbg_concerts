import functools, json, time, urllib.parse, urllib.request, urllib.robotparser

UA = "metal_gbg_concerts/0.1 (+https://github.com/mlveggo/metal_gbg_concerts)"


def get_text(url, params=None, body=None, headers={}):
    """GET, or POST body as JSON."""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, **headers})
    if body is not None:
        req.data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def get_json(url, params=None, pause=0.0, body=None, headers={}):
    time.sleep(pause)
    return json.loads(get_text(url, params, body, headers))


@functools.lru_cache
def _robots(root):
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(get_text(root + "/robots.txt").splitlines())
    except urllib.error.HTTPError as e:
        rp.allow_all = e.code == 404
        rp.disallow_all = not rp.allow_all
    except OSError:
        rp.disallow_all = True
    return rp


def allowed(url):
    """Honour robots.txt. A missing file allows, any other failure refuses."""
    parts = urllib.parse.urlsplit(url)
    return _robots(f"{parts.scheme}://{parts.netloc}").can_fetch(UA, url)


def require_allowed(url):
    if not allowed(url):
        raise RuntimeError("robots.txt does not allow (or could not be read for) " + url)
