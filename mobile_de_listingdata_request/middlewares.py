import logging
import threading

from curl_cffi import requests as curl
from scrapy import signals
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.http import HtmlResponse, Request
from twisted.internet import threads

from mobile_de_listingdata_request.headers import get_headers


class MobileDeRequestMiddleware(RetryMiddleware):
    """Fetch with curl_cffi.

    The Dalvik user agent and the Android impersonate target are what get a
    listing page back. No cookie jar is harvested up front. Cookies the
    response sets are kept and sent again until a response is invalid, then
    the jar is dropped and the request is retried with a new Dalvik user agent.
    """

    def __init__(self, settings):
        super().__init__(settings)
        self.timeout = settings.getfloat("CURL_TIMEOUT", 60.0)
        self.logger = logging.getLogger("scrapy.mobilede.request")
        self._cookies = {}
        self._lock = threading.Lock()

    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls(crawler.settings)
        crawler.signals.connect(middleware.spider_opened, signal=signals.spider_opened)
        return middleware

    def spider_opened(self, spider):
        spider.logger.info("Dalvik downloader ready; cookies are reused only after the site sets them")

    def process_request(self, request: Request, spider):
        return threads.deferToThread(self._fetch, request, spider)

    def process_response(self, request, response, spider):
        return response

    def _cookie_jar(self):
        with self._lock:
            return dict(self._cookies)

    def _store_cookies(self, resp):
        jar = getattr(resp, "cookies", None)
        if not jar:
            return
        try:
            incoming = dict(jar)
        except Exception:
            return
        if not incoming:
            return
        with self._lock:
            self._cookies.update(incoming)

    def _drop_cookies(self):
        with self._lock:
            self._cookies = {}

    def _fetch(self, request: Request, spider):
        last_response = None
        for attempt in range(self.max_retry_times + 1):
            cookies = self._cookie_jar()
            headers, impersonate = get_headers(
                pagination=bool(request.meta.get("pagination")),
                c=request.meta.get("category"),
            )
            request.meta["impersonate"] = impersonate
            try:
                resp = curl.get(
                    request.url,
                    headers=headers,
                    cookies=cookies or None,
                    impersonate=impersonate,
                    timeout=self.timeout,
                )
            except Exception as exc:
                self.logger.warning(
                    "request error on attempt %d/%d for %s: %s",
                    attempt + 1,
                    self.max_retry_times + 1,
                    request.url,
                    exc,
                )
                self._drop_cookies()
                continue

            last_response = resp
            if _valid_listing_response(resp):
                self._store_cookies(resp)
                self.logger.info(
                    "%s %s bytes=%d impersonate=%s cookies=%d",
                    resp.status_code,
                    request.url,
                    len(resp.content),
                    impersonate,
                    len(cookies),
                )
                resp_headers = [(k.encode(), v.encode()) for k, v in resp.headers.items()]
                return HtmlResponse(
                    url=str(resp.url),
                    status=resp.status_code,
                    headers=resp_headers,
                    body=resp.content,
                    request=request,
                    encoding=resp.encoding or "utf-8",
                )

            self.logger.warning(
                "invalid response status=%s bytes=%d on attempt %d/%d for %s; dropping cookies",
                resp.status_code,
                len(resp.content),
                attempt + 1,
                self.max_retry_times + 1,
                request.url,
            )
            self._drop_cookies()

        if last_response is not None:
            resp_headers = [(k.encode(), v.encode()) for k, v in last_response.headers.items()]
            return HtmlResponse(
                url=request.url,
                status=last_response.status_code,
                headers=resp_headers,
                body=last_response.content,
                request=request,
                encoding=last_response.encoding or "utf-8",
            )
        return HtmlResponse(url=request.url, status=503, body=b"", request=request, encoding="utf-8")


def _valid_listing_response(resp):
    if resp.status_code != 200:
        return False
    text = resp.text
    if "Access denied" in text or "Zugriff verweigert" in text:
        return False
    return "listingId" in text
