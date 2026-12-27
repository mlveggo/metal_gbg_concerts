import functools, http.client, json, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser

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
    """The rules in robots.txt, and why it could not be read if it couldn't.

    A failure that may pass (no answer, or a 5xx) is tried twice more. Other answers are final.
    """
    rp = urllib.robotparser.RobotFileParser()
    for pause in (5, 15, None):
        try:
            rp.parse(get_text(root + "/robots.txt").splitlines())
            return rp, None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rp.allow_all = True
                return rp, None
            problem, may_pass = repr(e), e.code >= 500
        except (OSError, http.client.HTTPException) as e:
            problem, may_pass = repr(e), True
        if not may_pass or pause is None:
            return rp, problem
        print(f"{root}/robots.txt: {problem}, trying again in {pause} s")
        time.sleep(pause)


def require_allowed(url):
    """Honour robots.txt. A missing file allows, any other failure refuses."""
    parts = urllib.parse.urlsplit(url)
    rp, problem = _robots(f"{parts.scheme}://{parts.netloc}")
    if problem:
        raise RuntimeError(f"robots.txt could not be read for {url}: {problem}")
    if not rp.can_fetch(UA, url):
        raise RuntimeError(f"robots.txt does not allow {url}")
