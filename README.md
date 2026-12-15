# mobile.de listing spider (Dalvik request)

This project is a note on one way Akamai's block on mobile.de search pages was handled. It is the request-only variant: no browser, and no proxy.

A desktop browser fingerprint needed a cookie jar taken after the homepage finished loading. This spider does not do that. The search page returns listings when the request uses a Dalvik user agent together with an Android Chrome TLS impersonation (`chrome99_android` or `chrome131_android`). The user agent is generated on every call, in this shape:

```
Dalvik/1.8.2 (Linux; U; Android 6.0.0; Android SDK built for x86 Build/OSR1.180418.026)
```

The `1.8` patch and the build suffix change each call. Akamai is bypassed without using cookies. The Dalvik user agent is what gets the listing HTML through.

## No proxy

Proxies are not used. `curl.get` is called with the URL, headers, impersonate target, timeout, and the cookie jar only. There is no `proxies=` argument, no `PROXY_LIST`, and `HttpProxyMiddleware` is set to `None` in `settings.py`. Traffic leaves from this machine.

## Cookies

The middleware still has a cookie jar, because a later response may set cookies and the next page can send them. The jar starts empty. Nothing is harvested from a browser.

- A valid listing response: keep whatever cookies that response set, and send that same jar on the following requests.
- An invalid response (not 200, an access-denied page, a body with no `listingId`, or a connection error): drop the jar and retry. Each retry builds a new Dalvik user agent and picks an impersonate target again. `RETRY_TIMES` is 4, so one URL gets up to 5 attempts.

The retry exists so a blocked answer is not treated as a finished page. The thing that changes on retry is the Dalvik user agent and the Android impersonate target, not a fresh cookie harvest.

## Requests

Scrapy does not download the pages. `MobileDeRequestMiddleware` runs `curl_cffi` in a worker thread and returns an `HtmlResponse`.

Page 1 is a document navigation: HTML `Accept`, referer `https://www.mobile.de/`, `Sec-Fetch-Mode: navigate`. The query is `c` (body style), `dam=false`, `isSearchRequest=true`, `od=up`, `ref=dsp`, `s=Car`, `sb=rel`, `vc=Car`.

Later pages are the same-origin refetch the site uses for the next page: `Accept: */*`, `Next-Url`, `Next-Router-State-Tree`, a search-page referer, `Sec-Fetch-Dest: empty`, `Sec-Fetch-Mode: cors`. The browser also sends `rsc: 1` on that refetch. That header is answered with 403, so it is left off and the body stays HTML the parser can read.

`next_page_url` sets `pageNumber`, `ref=srpNextPage`, and `refId` from the `searchId` on the current page. The next page is requested only after the current page is parsed, so `CONCURRENT_REQUESTS` is 1.

## Project layout

```
mobile_de_listingdata_request/
├── scrapy.cfg
├── outputs/
│   ├── mobile_de_request_ListingPageData.json
│   ├── mobile_de_request_InputData.json
│   └── mobile_de_request_NoData.json
└── mobile_de_listingdata_request/
    ├── settings.py
    ├── headers.py       # Dalvik user agent, impersonate target, pagination URL
    ├── middlewares.py   # curl_cffi, cookie reuse, retry
    ├── parser.py
    ├── items.py
    ├── pipelines.py
    └── spiders/mobile_de_request.py
```

## Run

```bash
cd /home/ganesh/Code/Spiders/sail_ai/Spiders/mobile_de_listingdata_request
scrapy crawl mobile_de_request -a category=Cabrio -a max_pages=5
```

Omit `-a category` to walk every body style. Omit `-a max_pages` to follow pagination until a page has no listings or no `refId`.

Output is `outputs/mobile_de_request_ListingPageData.json`. Image URLs are stored with `?rule=mo-1600`.
