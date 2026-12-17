import re
from urllib.parse import urlsplit

import tldextract

suffix = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


def parse(url: str) -> tuple[dict, str]:
    if re.search(r"[\s\x00-\x1f\\]", url) or len(url) > 4096:
        raise ValueError
    u = urlsplit(url)
    h = (u.hostname or "").rstrip(".")
    if u.scheme not in ("http", "https") or not h or u.port == 0:
        raise ValueError
    h = h.encode("idna").decode()
    if not re.fullmatch("[a-z0-9.:-]+", h):
        raise ValueError
    domain = suffix(h)
    h = h.removeprefix("www.")
    return {
        "host_length": len(h),
        "digits": sum(c.isdigit() for c in h),
        "hyphens": h.count("-"),
        "http": int(u.scheme == "http"),
        "userinfo": int("@" in u.netloc),
        "punycode": int("xn--" in h),
    }, domain.top_domain_under_public_suffix or h
