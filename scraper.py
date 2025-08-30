import os
import json
import re
import requests
import feedparser
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import google.generativeai as genai
from urllib.parse import urljoin

# --- Configuration ---
KEYWORDS = ["drone", "UAV", "DGCA", "Indian Drones", "drones news india"]
MIN_ARTICLES = 5

FEEDS = [
    # Google News
    "https://news.google.com/rss/search?q=latest+drone+news",
    "https://news.google.com/rss/search?q=UAV+technology",
    "https://news.google.com/rss/search?q=DGCA+drones+India",
    "https://news.google.com/rss/search?q=Indian+Drones",
    "https://news.google.com/rss/search?q=drones+news+india",

    # Major media outlets
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "https://feeds.reuters.com/reuters/worldNews",
    "https://www.theguardian.com/world/rss",
    "http://rss.cnn.com/rss/edition_world.rss",
]

OUTPUT_FILE = "data/articles.json"

# --- API Initialization ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file.")
genai.configure(api_key=GEMINI_API_KEY)


def fetch_rss(url: str):
    """Fetches and parses an RSS feed.
    Returns an empty feed if fetching fails.
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        return feedparser.parse(resp.text)
    except requests.exceptions.RequestException as e:
        print(f"Warning: Failed to fetch RSS feed {url}: {e}")
        return feedparser.parse("")


def resolve_google_news_link(url: str) -> str:
    """Follows Google News redirects to get the final article URL."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        resp.raise_for_status()
        return resp.url
    except requests.exceptions.RequestException:
        return url


def fetch_article_thumbnail(url: str) -> str | None:
    """Scrapes the article page to find a suitable thumbnail image."""
    if not url:
        return None
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        for img in soup.find_all("img"):
            src = img.get("src")
            if not src or src.startswith('data:image'):
                continue

            if not re.search(r'\.(jpg|jpeg|png|webp|gif|svg)', src.lower()):
                continue

            if any(keyword in src.lower() for keyword in ['logo', 'icon', 'avatar', 'spinner', 'loading', 'ad']):
                continue
            
            try:
                width = int(img.get('width', 201))
                height = int(img.get('height', 201))
                if (width < 200) or (height < 200):
                    continue
            except (ValueError, TypeError):
                pass
            
            best_img_src = urljoin(url, src)
            print(f"    - Found candidate image: {best_img_src}")
            return best_img_src

        return None
    except requests.exceptions.RequestException as e:
        print(f"    - Warning: Could not fetch thumbnail from {url}: {e}")
        return None


def fetch_article_text(url: str) -> str:
    """Fetches and extracts the main text content from an article page."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        article_body = soup.find("article") or soup.find("main") or soup
        paragraphs = [p.get_text() for p in article_body.find_all("p")]
        return " ".join(paragraphs).strip()
    except requests.exceptions.RequestException:
        return ""


def summarize_with_gemini(text: str, url: str = None) -> str:
    """Generates a summary, hashtags, and keywords for the given text using the Gemini API."""
    prompt = f"""
    Summarize this article in 2–3 concise paragraphs.
    Also provide:
    - 3–5 relevant hashtags
    - 5–7 trending keywords

    Article Text:
    {text}
    """
    if url:
        prompt += f"\nArticle URL: {url}"

    try:
        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"    - Error: Gemini summarization failed: {e}")
        return text[:500] + "..."  # Fallback to a truncated version


def extract_fields_from_gemini(summary_text: str) -> tuple[str, list, list]:
    """Parses Gemini output to extract summary, hashtags, and keywords."""
    hashtags = re.findall(r'#\w+', summary_text)
    
    keywords_match = re.search(r"(Keywords|Trending keywords)[:\-]?\s*(.*)", summary_text, re.IGNORECASE)
    keywords = []
    if keywords_match:
        keywords_line = keywords_match.group(2)
        keywords = [kw.strip() for kw in re.split(r'[,
]', keywords_line) if kw.strip()]

    summary_clean = re.sub(r'#\w+', '', summary_text)
    summary_clean = re.sub(r'(Keywords|Trending keywords)[:\-]?.*', '', summary_clean, flags=re.IGNORECASE)
    summary_clean = re.sub(r'https?://\S+', '', summary_clean)
    summary_clean = re.sub(r'\n+', '\n', summary_clean).strip()

    return summary_clean, hashtags, keywords


def clean_text(text: str) -> str:
    """Removes extra whitespace and HTML tags from text."""
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'[\n\r\t]+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\.{2,}', '.', text)
    text = re.sub(r'\s*\.\s*', '. ', text)
    return text.strip()


def scrape():
    """Main scraping pipeline."""
    collected = []
    processed_links = set()

    for feed_url in FEEDS:
        feed = fetch_rss(feed_url)
        print(f"- Processing feed: {feed_url} ({len(feed.entries)} entries)")

        for entry in feed.entries:
            title = entry.get("title", "")
            article_link = entry.get("link", "")
            summary_html = entry.get("summary", "")

            if "news.google.com" in feed_url:
                summary_soup = BeautifulSoup(summary_html, 'html.parser')
                link_tag = summary_soup.find('a')
                if link_tag:
                    google_url = link_tag['href']
                    article_link = resolve_google_news_link(google_url)

            if article_link in processed_links or not any(kw.lower() in title.lower() for kw in KEYWORDS):
                continue

            print(f"  - Found matching article: {title}")

            thumbnail = fetch_article_thumbnail(article_link)

            text = fetch_article_text(article_link)
            if not text:
                text = summary_html or entry.get("description", "")
            text = clean_text(text)
            if not text or len(text) < 100:
                continue

            gemini_output = summarize_with_gemini(text, url=article_link)
            summary_clean, hashtags, keywords = extract_fields_from_gemini(gemini_output)

            if not thumbnail:
                urls = re.findall(r'(https?://\S+\.(?:jpg|jpeg|png|webp))', gemini_output)
                if urls:
                    thumbnail = urls[0]
                    print(f"    - Found fallback image via Gemini: {thumbnail}")

            collected.append({
                "title": title,
                "link": article_link,
                "summary": summary_clean,
                "hashtags": hashtags,
                "keywords": keywords,
                "image": thumbnail,
            })
            processed_links.add(article_link)

            if len(collected) >= MIN_ARTICLES:
                break
        if len(collected) >= MIN_ARTICLES:
            break

    os.makedirs("data", exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(collected, f, indent=2, ensure_ascii=False)
    
    print(f"\nSaved {len(collected)} articles to {OUTPUT_FILE}")


if __name__ == "__main__":
    scrape()