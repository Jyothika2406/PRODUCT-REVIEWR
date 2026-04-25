"""
Real review scraper — no fake/mock data ever.

URL strategy:
  - Amazon / Flipkart  → Selenium (real reviews + product image)
  - Meesho / Myntra / any WAF-blocked site →
        1. Extract clean product name from URL slug
        2. Try og:image for product image
        3. Search Reddit + BestBuy + review sites with progressive query fallback

Name strategy:
  - Reddit (global + Indian subreddits)
  - Best Buy reviews API
  - DuckDuckGo → Trustpilot / G2 / Sitejabber
"""

import requests
import logging
import time
import re
from urllib.parse import urlparse, quote_plus, unquote
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)

REDDIT_HEADERS = {
    "User-Agent": "ProductReviewAnalyzer/1.0 (academic research)",
    "Accept": "application/json",
}
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# Sites that block all automated access
BLOCKED_DOMAINS = [
    "meesho.com", "myntra.com", "snapdeal.com",
    "nykaa.com", "ajio.com", "tatacliq.com",
]


def _make_driver():
    """Headless Chrome with anti-detection flags."""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--window-size=1280,900")
    opts.add_argument("--lang=en-US")
    opts.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
    opts.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    opts.add_experimental_option("useAutomationExtension", False)
    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=opts)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": (
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"
            "Object.defineProperty(navigator,'plugins',{get:()=>[1,2,3]});"
            "window.chrome={runtime:{}};"
        )
    })
    return driver


class ReviewScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(BROWSER_HEADERS)

    # ── public entry point ──────────────────────────────────────────── #

    def scrape_reviews(self, product_input: str, max_reviews: int = 50) -> list:
        if self._is_url(product_input):
            return self._scrape_url(product_input, max_reviews)
        return self._search_with_fallback(product_input, max_reviews)

    # ── URL dispatcher ──────────────────────────────────────────────── #

    def _scrape_url(self, url: str, max_reviews: int) -> list:
        domain = urlparse(url).netloc.lower()
        if any(d in domain for d in BLOCKED_DOMAINS):
            return self._scrape_blocked_site(url, max_reviews)
        if "flipkart" in domain:
            return self._scrape_flipkart(url, max_reviews)
        if "amazon" in domain:
            return self._scrape_amazon(url, max_reviews)
        return self._scrape_generic_selenium(url, max_reviews)

    # ── Blocked sites (Meesho, Myntra, etc.) ───────────────────────── #

    def _scrape_blocked_site(self, url: str, max_reviews: int) -> list:
        product_name  = self._extract_product_name_from_url(url)
        product_image = self._fetch_product_image(url)
        logger.info(f"[Blocked] Product: '{product_name}', image: {bool(product_image)}")

        reviews = self._search_with_fallback(product_name, max_reviews)

        if product_image:
            for r in reviews:
                r["product_image"] = product_image
        return reviews

    # ── Progressive query fallback ──────────────────────────────────── #

    def _search_with_fallback(self, product_name: str, max_reviews: int) -> list:
        """
        Try progressively shorter queries until we get results.
        e.g. "LG Frost Free Inverter Refrigerator GL B257HDSY"
          → "LG Frost Free Inverter Refrigerator"
          → "LG Frost Free Refrigerator"
          → "LG Refrigerator"
        """
        queries = self._build_query_variants(product_name)
        logger.info(f"Query variants to try: {queries}")

        for query in queries:
            reviews = self._search_by_name(query, max_reviews)
            if reviews:
                logger.info(f"Got {len(reviews)} reviews with query: '{query}'")
                return reviews
            logger.info(f"No results for: '{query}'")

        return []

    def _build_query_variants(self, product_name: str) -> list:
        words   = product_name.split()
        queries = []

        # Full name
        queries.append(product_name)

        # Remove trailing model numbers (all-caps or alphanumeric codes)
        # e.g. "LG Frost Free Inverter Refrigerator GL B257HDSY" → remove "GL B257HDSY"
        clean = re.sub(r"\s+[A-Z]{1,3}[-\s]?[A-Z0-9]{3,10}$", "", product_name).strip()
        if clean and clean != product_name:
            queries.append(clean)

        # First 5 words
        if len(words) > 5:
            queries.append(" ".join(words[:5]))

        # First 4 words
        if len(words) > 4:
            queries.append(" ".join(words[:4]))

        # First 3 words
        if len(words) > 3:
            queries.append(" ".join(words[:3]))

        # First 2 words (brand + category)
        if len(words) > 2:
            queries.append(" ".join(words[:2]))

        # Deduplicate preserving order
        seen, unique = set(), []
        for q in queries:
            q = q.strip()
            if q and q not in seen:
                seen.add(q)
                unique.append(q)
        return unique

    # ── Multi-source name search ─────────────────────────────────────── #

    def _search_by_name(self, product_name: str, max_reviews: int) -> list:
        reviews: list = []

        # Reddit
        r = self._scrape_reddit(product_name, max_reviews)
        reviews.extend(r)
        logger.info(f"[Reddit] '{product_name}' → {len(r)}")
        if len(reviews) >= max_reviews:
            return reviews[:max_reviews]

        # Best Buy
        r = self._scrape_bestbuy(product_name, max_reviews - len(reviews))
        reviews.extend(r)
        logger.info(f"[BestBuy] '{product_name}' → {len(r)}")
        if len(reviews) >= max_reviews:
            return reviews[:max_reviews]

        # DuckDuckGo → review sites
        r = self._scrape_via_ddg(product_name, max_reviews - len(reviews))
        reviews.extend(r)
        logger.info(f"[DDG] '{product_name}' → {len(r)}")

        return reviews[:max_reviews]

    # ── Reddit ──────────────────────────────────────────────────────── #

    def _scrape_reddit(self, product_name: str, max_reviews: int) -> list:
        reviews = []
        q_review = quote_plus(f"{product_name} review")
        q_plain  = quote_plus(product_name)

        paths = [
            f"search.json?q={q_review}&sort=relevance&limit=25&type=link",
            f"search.json?q={q_plain}&sort=relevance&limit=25&type=link",
            f"r/india/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/IndiaShopping/search.json?q={q_plain}&restrict_sr=1&limit=25",
            f"r/IndianGaming/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/reviews/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/BuyItForLife/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/gadgets/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/headphones/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/Appliances/search.json?q={q_review}&restrict_sr=1&limit=25",
            f"r/homeappliances/search.json?q={q_review}&restrict_sr=1&limit=25",
        ]

        for path in paths:
            if len(reviews) >= max_reviews:
                break
            try:
                resp = requests.get(
                    f"https://www.reddit.com/{path}",
                    headers=REDDIT_HEADERS, timeout=10
                )
                if resp.status_code != 200:
                    continue

                for post in resp.json().get("data", {}).get("children", []):
                    pd       = post.get("data", {})
                    selftext = pd.get("selftext", "").strip()
                    title    = pd.get("title", "").strip()

                    if selftext in ("", "[deleted]", "[removed]"):
                        if len(title) > 30:
                            reviews.append({"text": title, "rating": None, "source": "reddit"})
                    else:
                        full = f"{title}. {selftext}" if title else selftext
                        if len(full) > 50:
                            reviews.append({"text": full[:600], "rating": None, "source": "reddit"})

                    if len(reviews) >= max_reviews:
                        break

                time.sleep(0.4)
            except Exception as e:
                logger.warning(f"Reddit {path}: {e}")

        # Top comments from best post
        if len(reviews) < max_reviews:
            try:
                reviews.extend(
                    self._reddit_top_comments(product_name, max_reviews - len(reviews))
                )
            except Exception:
                pass

        return reviews

    def _reddit_top_comments(self, product_name: str, limit: int) -> list:
        if limit <= 0:
            return []
        query = quote_plus(f"{product_name} review")
        resp  = requests.get(
            f"https://www.reddit.com/search.json?q={query}&sort=relevance&limit=5",
            headers=REDDIT_HEADERS, timeout=10
        )
        if resp.status_code != 200:
            return []
        posts = resp.json().get("data", {}).get("children", [])
        if not posts:
            return []
        best      = max(posts, key=lambda p: p["data"].get("num_comments", 0))
        permalink = best["data"].get("permalink", "")
        if not permalink:
            return []
        time.sleep(0.5)
        resp2 = requests.get(
            f"https://www.reddit.com{permalink}.json?limit=30&depth=1",
            headers=REDDIT_HEADERS, timeout=10
        )
        if resp2.status_code != 200:
            return []
        reviews = []
        try:
            for c in resp2.json()[1]["data"]["children"]:
                body = c.get("data", {}).get("body", "").strip()
                if body and body not in ("[deleted]", "[removed]") and len(body) > 40:
                    reviews.append({"text": body[:500], "rating": None, "source": "reddit_comment"})
                if len(reviews) >= limit:
                    break
        except Exception:
            pass
        return reviews

    # ── Best Buy ────────────────────────────────────────────────────── #

    def _scrape_bestbuy(self, product_name: str, max_reviews: int) -> list:
        reviews = []
        try:
            resp = self.session.get(
                f"https://www.bestbuy.com/site/searchpage.jsp?st={quote_plus(product_name)}",
                timeout=12
            )
            soup = BeautifulSoup(resp.content, "html.parser")
            product_link = None
            for a in soup.select("a.image-link, a.sku-title"):
                href = a.get("href", "")
                if "/site/" in href and ".p" in href:
                    product_link = ("https://www.bestbuy.com" + href) if href.startswith("/") else href
                    break
            if not product_link:
                return []
            sku_match = re.search(r"/(\d{7,})/p", product_link)
            if not sku_match:
                return []
            api_resp = self.session.get(
                f"https://www.bestbuy.com/ugc/v2/reviews?sku={sku_match.group(1)}"
                f"&page=1&pageSize={min(max_reviews, 20)}&sort=MOST_RECENT&source=all",
                timeout=12
            )
            if api_resp.status_code != 200:
                return []
            for item in api_resp.json().get("topics", []):
                text = item.get("text", "").strip()
                if text and len(text) > 20:
                    reviews.append({
                        "text":   text[:600],
                        "rating": float(item["rating"]) if item.get("rating") else None,
                        "source": "bestbuy",
                    })
                if len(reviews) >= max_reviews:
                    break
        except Exception as e:
            logger.warning(f"BestBuy: {e}")
        return reviews

    # ── DuckDuckGo → review sites ────────────────────────────────────── #

    def _scrape_via_ddg(self, product_name: str, max_reviews: int) -> list:
        reviews = []
        query   = quote_plus(
            f"{product_name} reviews site:trustpilot.com OR site:g2.com "
            f"OR site:sitejabber.com OR site:pcmag.com OR site:rtings.com"
        )
        try:
            resp = self.session.get(
                f"https://html.duckduckgo.com/html/?q={query}", timeout=12
            )
            soup = BeautifulSoup(resp.content, "html.parser")
            urls = []
            for a in soup.select("a.result__url, a.result__a"):
                href = a.get("href", "")
                if href and href.startswith("http") and any(
                    d in href for d in
                    ["trustpilot.com", "g2.com", "sitejabber.com", "pcmag.com", "rtings.com"]
                ):
                    urls.append(href)
                if len(urls) >= 4:
                    break
            for url in urls:
                if len(reviews) >= max_reviews:
                    break
                reviews.extend(self._scrape_review_page(url, max_reviews - len(reviews)))
                time.sleep(0.8)
        except Exception as e:
            logger.warning(f"DDG: {e}")
        return reviews

    def _scrape_review_page(self, url: str, max_reviews: int) -> list:
        reviews = []
        try:
            resp = self.session.get(url, timeout=12)
            soup = BeautifulSoup(resp.content, "html.parser")
            for sel in [
                "p[data-service-review-text-typography]",
                "[itemprop='reviewBody']",
                "[class*='review-text']", "[class*='reviewText']",
                "[class*='review-body']", "[class*='reviewBody']",
            ]:
                for el in soup.select(sel):
                    text = el.get_text(separator=" ", strip=True)
                    if 40 < len(text) < 2000 and not text.lower().startswith("cookie"):
                        reviews.append({"text": text[:600], "rating": None,
                                        "source": urlparse(url).netloc})
                    if len(reviews) >= max_reviews:
                        break
                if reviews:
                    break
        except Exception as e:
            logger.warning(f"Review page {url}: {e}")
        return reviews

    # ── Flipkart (Selenium) ─────────────────────────────────────────── #

    def _scrape_flipkart(self, url: str, max_reviews: int) -> list:
        """
        Flipkart scraper:
        1. Load product page → get title + image + reviews page URL
        2. Load reviews page → scrape real review text using current CSS classes
        """
        logger.info(f"[Flipkart] Loading: {url}")
        driver        = None
        reviews       = []
        product_image = None
        product_title = None
        reviews_url   = None

        try:
            driver = _make_driver()
            driver.get(url)

            # Close login popup if present
            try:
                WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR,
                        "button._2KpZ6l, button._2doB4z, span._30XB9F"))
                ).click()
            except Exception:
                pass

            time.sleep(3)
            soup = BeautifulSoup(driver.page_source, "html.parser")

            # Product title
            for sel in ["span.B_NuCI", "span.VU-ZEz", "h1"]:
                el = soup.select_one(sel)
                if el:
                    product_title = el.get_text(strip=True)
                    break

            # Product image — try multiple selectors
            for sel in ["img._396cs4", "img._2r_T1I", "img.DByuf4",
                        "div._3kidJX img", "img._2amPTt", "img._2r_T1I"]:
                el = soup.select_one(sel)
                if el and el.get("src"):
                    product_image = el["src"]
                    break
            # Fallback: any rukminim CDN image (Flipkart's image CDN)
            if not product_image:
                for img in soup.find_all("img"):
                    src = img.get("src", "")
                    if "rukminim" in src and "128" in src:
                        product_image = src
                        break

            # Find the reviews page URL from product page links
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "/product-reviews/" in href and "pid=" in href:
                    reviews_url = "https://www.flipkart.com" + href if href.startswith("/") else href
                    # Remove extra params after &lid
                    reviews_url = re.sub(r"&lid.*$", "", reviews_url)
                    break

            logger.info(f"[Flipkart] Title: {product_title}, Reviews URL: {reviews_url}")

            # Load reviews page
            if reviews_url:
                driver.get(reviews_url)
                time.sleep(3)
                # Scroll to load all reviews
                for pct in [0.3, 0.6, 1.0]:
                    driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {pct})")
                    time.sleep(1.2)

                soup2 = BeautifulSoup(driver.page_source, "html.parser")

                # Current Flipkart review text selectors (2024-2025)
                review_selectors = [
                    "div.css-146c3p1",      # main review text (confirmed working)
                    "span.css-1jxf684",     # review text span
                    "div.z9E0IG",           # older class
                    "div.t-ZTKy",           # older class
                    "div._6K-7Co",          # older class
                    "div.row._3b3OkX",      # older class
                    "[itemprop='reviewBody']",
                ]

                for sel in review_selectors:
                    els = soup2.select(sel)
                    for el in els:
                        text = el.get_text(separator=" ", strip=True)
                        # Filter: real review text, not nav/footer
                        if (30 < len(text) < 1000
                                and not any(skip in text for skip in
                                    ["Flipkart", "Login", "Sign Up", "Wishlist",
                                     "Become a Seller", "Customer Care"])):
                            reviews.append({
                                "text":          text[:600],
                                "rating":        None,
                                "source":        "flipkart",
                                "product_image": product_image,
                                "real_product_title": product_title,
                            })
                        if len(reviews) >= max_reviews:
                            break
                    if reviews:
                        break

            logger.info(f"[Flipkart] {len(reviews)} reviews, image: {bool(product_image)}")

        except Exception as e:
            logger.error(f"[Flipkart] {e}")
        finally:
            if driver:
                driver.quit()

        # If Flipkart scraping failed, fall back to open-source search with real title
        if not reviews:
            search_name = product_title or self._extract_product_name_from_url(url)
            logger.info(f"[Flipkart] Falling back to open-source search: '{search_name[:60]}'")
            reviews = self._search_with_fallback(search_name, max_reviews)
            if product_image:
                for r in reviews:
                    r["product_image"] = product_image

        return reviews[:max_reviews]

    # ── Amazon (Selenium) ───────────────────────────────────────────── #

    def _scrape_amazon(self, url: str, max_reviews: int) -> list:
        """
        1. Load Amazon product page → get REAL product title + image
        2. Try to get reviews from the page (often blocked without login)
        3. Fall back to open-source search using the REAL product title
        """
        logger.info(f"[Amazon] Loading product page: {url}")
        driver        = None
        product_image = None
        product_title = None

        try:
            driver = _make_driver()

            # Strip tracking params — use clean /dp/ASIN URL
            asin_match = re.search(r"/dp/([A-Z0-9]{10})", url)
            clean_url  = (f"https://www.amazon.in/dp/{asin_match.group(1)}"
                          if asin_match else url)

            driver.get(clean_url)
            time.sleep(4)

            soup = BeautifulSoup(driver.page_source, "html.parser")

            # Real product title
            title_el = soup.select_one("#productTitle, h1.a-size-large")
            if title_el:
                product_title = title_el.get_text(strip=True)
                logger.info(f"[Amazon] Title: {product_title[:80]}")

            # Product image
            for sel in ["#landingImage", "#imgBlkFront", "img.a-dynamic-image"]:
                img = soup.select_one(sel)
                if img and img.get("src"):
                    product_image = img["src"]
                    break

            # Try reviews directly on product page
            reviews = []
            for el in soup.find_all("div", {"data-hook": "review"})[:max_reviews]:
                body = el.find("span", {"data-hook": "review-body"})
                if not body:
                    continue
                text = body.get_text(strip=True)
                rating = None
                star_el = el.find("i", {"data-hook": "review-star-rating"})
                if star_el:
                    try:
                        rating = float(star_el.get_text().split()[0])
                    except Exception:
                        pass
                if len(text) > 20:
                    reviews.append({"text": text[:600], "rating": rating,
                                    "source": "amazon", "product_image": product_image})

            if reviews:
                logger.info(f"[Amazon] Got {len(reviews)} reviews from product page")
                return reviews[:max_reviews]

            logger.info("[Amazon] No reviews on product page (login required) — using open sources")

        except Exception as e:
            logger.error(f"[Amazon] Selenium error: {e}")
        finally:
            if driver:
                driver.quit()

        # Use REAL product title from Amazon for much better search accuracy
        search_name = product_title or self._extract_product_name_from_url(url)
        logger.info(f"[Amazon] Searching open sources: '{search_name[:70]}'")

        reviews = self._search_with_fallback(search_name, max_reviews)

        # Attach the real Amazon product image + title to all reviews
        for r in reviews:
            if product_image:
                r["product_image"] = product_image
            if product_title:
                r["real_product_title"] = product_title

        return reviews

    # ── Generic Selenium ────────────────────────────────────────────── #

    def _scrape_generic_selenium(self, url: str, max_reviews: int) -> list:
        driver = None
        reviews = []
        try:
            driver = _make_driver()
            driver.get(url)
            time.sleep(3)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight * 0.7)")
            time.sleep(2)
            soup = BeautifulSoup(driver.page_source, "html.parser")
            for sel in ["[itemprop='reviewBody']", "[class*='review-text']",
                        "[class*='reviewText']", "[class*='review-body']"]:
                for el in soup.select(sel):
                    text = el.get_text(separator=" ", strip=True)
                    if 30 < len(text) < 1500:
                        reviews.append({"text": text[:600], "rating": None,
                                        "source": urlparse(url).netloc})
                    if len(reviews) >= max_reviews:
                        break
                if reviews:
                    break
        except Exception as e:
            logger.error(f"[Generic] {e}")
        finally:
            if driver:
                driver.quit()
        return reviews[:max_reviews]

    # ── Product image from og:image / CDN ───────────────────────────── #

    def _fetch_product_image(self, url: str) -> str | None:
        try:
            resp    = self.session.get(url, timeout=10, stream=True)
            content = b""
            for chunk in resp.iter_content(chunk_size=1024):
                content += chunk
                if len(content) > 8192:
                    break
            soup = BeautifulSoup(content, "html.parser")

            og = soup.find("meta", property="og:image")
            if og and og.get("content"):
                return og["content"]

            tw = soup.find("meta", attrs={"name": "twitter:image"})
            if tw and tw.get("content"):
                return tw["content"]

            import json as _json
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    data = _json.loads(script.string or "")
                    if isinstance(data, dict):
                        img = data.get("image") or data.get("thumbnail")
                        if img:
                            return img if isinstance(img, str) else img[0]
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Image fetch: {e}")

        # Meesho CDN fallback
        if "meesho" in urlparse(url).netloc:
            serial = re.search(r"/p/([a-z0-9]+)$", url, re.I)
            if serial:
                cdn = f"https://images.meesho.com/images/products/{serial.group(1)}/512x512.jpg"
                try:
                    if self.session.head(cdn, timeout=5).status_code == 200:
                        return cdn
                except Exception:
                    pass
        return None

    # ── helpers ──────────────────────────────────────────────────────── #

    def _is_url(self, text: str) -> bool:
        try:
            r = urlparse(text)
            return bool(r.scheme and r.netloc)
        except Exception:
            return False

    def _extract_product_name_from_url(self, url: str) -> str:
        """
        Extract clean product name from URL slug.
        Removes short ID segments like 'p', 'dp', '6o9ume', 'abc123'.
        """
        path  = urlparse(url).path
        parts = [p for p in path.split("/") if p]

        # Skip known non-name path segments
        skip = {"p", "dp", "product", "item", "buy", "s", "ref", "detail", "reviews"}
        name_parts = [p for p in parts if p.lower() not in skip]

        # Pick the longest slug that looks like a product name (has hyphens, is long)
        slug = ""
        for part in sorted(name_parts, key=len, reverse=True):
            if "-" in part and len(part) > 15:
                slug = part
                break
        if not slug and name_parts:
            slug = max(name_parts, key=len)

        # Convert to readable name
        name = re.sub(r"[-_]+", " ", slug).strip()
        name = unquote(name).strip()

        # Remove trailing short alphanumeric IDs (serial codes like "6o9ume", "hdsy")
        name = re.sub(r"\s+[a-z0-9]{4,10}$", "", name, flags=re.I).strip()

        if len(name) < 5:
            name = urlparse(url).netloc.replace("www.", "").split(".")[0]

        return name.title()

    def get_sample_data(self) -> list:
        return []
