"""One download of I.K.E.'s own (a list it keeps up to date by itself), in one place: https only, from
the one host it is meant to come from and never redirected away, its size bounded, the browser's own
User-Agent (or a plain one where a server refuses it), no cookies. Dark Reader's lists (darklists.py),
Brave's debounce list (debounce.py) and Mozilla's revocation lists (crlitefetch.py) come this way.
Blocking: their background threads call it.
"""

from urllib.parse import urlsplit


def fetch(url, host, limit, opener=None, name="", agent=None):
    """The bytes at url (at most limit), or ValueError. opener: the tests' stand-in for doh.urlopen
    (encrypted DNS when it is on); agent: the User-Agent, the browser's own when None."""
    import urllib.request

    from . import osinfo
    if opener is None:
        from . import doh
        opener = doh.urlopen
    prefix = name + ": " if name else ""
    req = urllib.request.Request(url, headers={"User-Agent": agent or osinfo.browser_user_agent()})
    with opener(req, timeout=40) as r:
        final = urlsplit(r.geturl())
        if final.scheme != "https" or (final.hostname or "").lower() != host:
            raise ValueError("%sredirected away from %s" % (prefix, host))
        length = r.headers.get("Content-Length")
        if length and int(length) > limit:
            raise ValueError("%stoo large" % prefix)
        raw = r.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("%stoo large" % prefix)
    return raw
