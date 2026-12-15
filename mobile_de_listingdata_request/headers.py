import random
from urllib.parse import urlencode

IMPERSONATE_TARGETS = ("chrome99_android", "chrome131_android")

SEARCH_URL = "https://suchen.mobile.de/fahrzeuge/search.html"
# Router tree for a refetch of /fahrzeuge/search.html. The browser also sends
# `rsc: 1`; Akamai answers that header with 403, so pagination omits it and
# the response stays the HTML document the parser reads.
_NEXT_ROUTER_STATE_TREE = (
    "%5B%22%22%2C%7B%22children%22%3A%5B%22(srp)%22%2C%7B%22children%22%3A%5B%22(routes)%22%2C"
    "%7B%22children%22%3A%5B%22fahrzeuge%22%2C%7B%22children%22%3A%5B%22search.html%22%2C"
    "%7B%22children%22%3A%5B%22__PAGE__%22%2C%7B%7D%2Cnull%2C%22refetch%22%2C0%5D%7D%2Cnull%2Cnull%2C0%5D%7D%2C"
    "null%2Cnull%2C0%5D%7D%2Cnull%2Cnull%2C0%5D%7D%2Cnull%2Cnull%2C0%5D%7D%2Cnull%2Cnull%2C16%5D"
)

CATEGORIES = (
    "Cabrio",
    "OffRoad",
    "SmallCar",
    "EstateCar",
    "Limousine",
    "SportsCar",
    "Van",
    "OtherCar",
)


def dalvik_user_agent():
    """A new Dalvik user agent on every call.

    Shape: Dalvik/1.8.2 (Linux; U; Android 6.0.0; Android SDK built for x86 Build/OSR1.180418.026)
    """
    minor = random.randint(1, 9)
    build = random.randint(26, 29)
    return (
        f"Dalvik/1.8.{minor} (Linux; U; Android 6.0.0; "
        f"Android SDK built for x86 Build/OSR1.180418.{build:03d})"
    )


def first_page_url(category):
    params = {
        "c": category,
        "dam": "false",
        "isSearchRequest": "true",
        "od": "up",
        "ref": "dsp",
        "s": "Car",
        "sb": "rel",
        "vc": "Car",
    }
    return f"{SEARCH_URL}?{urlencode(params)}"


def next_page_url(c, page_number, ref_id):
    """Search URL for a later results page. c, page_number, and ref_id come from the caller."""
    params = {
        "c": c,
        "dam": "false",
        "isSearchRequest": "true",
        "od": "up",
        "pageNumber": str(page_number),
        "ref": "srpNextPage",
        "refId": ref_id,
        "s": "Car",
        "sb": "rel",
        "vc": "Car",
    }
    return f"{SEARCH_URL}?{urlencode(params)}"


def get_headers(pagination=False, c=None):
    """Return headers and one Android impersonate target.

    pagination=True builds the same-origin search refetch headers. `c` is the
    category used in the referer. The user agent is a new Dalvik string each call.
    """
    impersonate = random.choice(IMPERSONATE_TARGETS)
    if pagination:
        referer = SEARCH_URL + "?" + urlencode({
            "c": c or "Cabrio",
            "dam": "false",
            "isSearchRequest": "true",
            "ref": "dsp",
            "s": "Car",
            "vc": "Car",
        })
        headers = {
            "User-Agent": dalvik_user_agent(),
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Next-Router-State-Tree": _NEXT_ROUTER_STATE_TREE,
            "Next-Url": "/fahrzeuge/search.html",
            "Referer": referer,
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "Priority": "u=1, i",
        }
        return headers, impersonate

    headers = {
        "User-Agent": dalvik_user_agent(),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Sec-GPC": "1",
        "Connection": "keep-alive",
        "Referer": "https://www.mobile.de/",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-site",
        "Sec-Fetch-User": "?1",
        "Priority": "u=0, i",
    }
    return headers, impersonate
