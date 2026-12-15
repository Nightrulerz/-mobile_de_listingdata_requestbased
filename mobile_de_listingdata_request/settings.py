# Scrapy settings for mobile_de_listingdata_request project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html

import os
import sys

BOT_NAME = "mobile_de_listingdata_request"

SPIDER_MODULES = ["mobile_de_listingdata_request.spiders"]
NEWSPIDER_MODULE = "mobile_de_listingdata_request.spiders"

# Crawl responsibly by identifying yourself (and your website) on the user-agent
#USER_AGENT = "mobile_de_listingdata_request (+http://www.yourdomain.com)"

# Obey robots.txt rules
ROBOTSTXT_OBEY = False

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

RETRY_TIMES = 4
RETRY_HTTP_CODES = [500, 502, 503, 504, 522, 524, 408, 429, 403, 407]

# Headers, Android impersonation, and cookie reuse are applied in the
# downloader. No proxy.
DOWNLOADER_MIDDLEWARES = {
    "mobile_de_listingdata_request.middlewares.MobileDeRequestMiddleware": 90,
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": None,
    "scrapy.downloadermiddlewares.httpproxy.HttpProxyMiddleware": None,
    "scrapy.downloadermiddlewares.httpcompression.HttpCompressionMiddleware": None,
}

CURL_TIMEOUT = 60
DOWNLOAD_TIMEOUT = 90

ITEM_PIPELINES = {
    "mobile_de_listingdata_request.pipelines.MultiFileExportPipeline": 300,
}

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_ENABLED = True
if not sys.stdout.isatty():
    import logging
    from logging.handlers import RotatingFileHandler
    _log_file = os.getenv("LOG_FILE", "spider.log")
    _handler = RotatingFileHandler(
        _log_file,
        maxBytes=50 * 1024 * 1024,
        backupCount=10,
        encoding="utf-8",
    )
    _handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(name)s] %(levelname)s: %(message)s"
    ))
    logging.root.addHandler(_handler)
    logging.root.setLevel(LOG_LEVEL)

# Each next page needs the refId from the page before it.
CONCURRENT_REQUESTS = int(os.getenv("CONCURRENCY", 1))
CONCURRENT_REQUESTS_PER_DOMAIN = int(os.getenv("CONCURRENCY", 1))
REACTOR_THREADPOOL_MAXSIZE = int(os.getenv("REACTOR_THREADS", 8))
DOWNLOAD_DELAY = float(os.getenv("DOWNLOAD_DELAY", 0))
