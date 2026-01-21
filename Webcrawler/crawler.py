import requests
from bs4 import BeautifulSoup
from collections import deque
from urllib.parse import urljoin, urlparse


class Crawler:
    def __init__(self, seed_url, max_pages=30):
        self.seed_url = seed_url
        self.max_pages = max_pages
        self.visited = set()
        self.index = {}  # { url: text }

    def is_valid(self, url):
        # Only crawl the same domain to prevent spidering the entire internet
        parsed_seed = urlparse(self.seed_url)
        parsed_url = urlparse(url)
        return parsed_seed.netloc == parsed_url.netloc

    def crawl(self):
        queue = deque([self.seed_url])
        # Pretend to be a real browser to avoid getting blocked
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

        while queue and len(self.visited) < self.max_pages:
            url = queue.popleft()

            if url in self.visited:
                continue

            try:
                print(f"Crawling: {url}")
                response = requests.get(url, headers=headers, timeout=5)

                # Skip if not HTML (e.g., PDF, image)
                if "text/html" not in response.headers.get("Content-Type", ""):
                    continue

                soup = BeautifulSoup(response.text, 'html.parser')

                # 1. Clean and Save Text
                # Remove scripts and styles so we only search visible text
                for script in soup(["script", "style"]):
                    script.extract()

                text = soup.get_text(separator=' ', strip=True)
                self.index[url] = text
                self.visited.add(url)

                # 2. Find new links
                for link in soup.find_all('a', href=True):
                    abs_url = urljoin(url, link['href'])
                    # Remove query parameters (like ?session_id=123) for cleaner URLs
                    abs_url = abs_url.split('#')[0].split('?')[0]

                    if self.is_valid(abs_url) and abs_url not in self.visited:
                        queue.append(abs_url)

            except Exception as e:
                print(f"Failed {url}: {e}")

        return self.index