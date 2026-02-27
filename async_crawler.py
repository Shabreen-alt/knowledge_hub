import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import logging
import time

# Configure logging
logger = logging.getLogger("AsyncCrawler")

class AsyncCrawler:
    def __init__(self, base_url, max_concurrent=10, allowed_domains=None, crawl_subdomains=True):
        self.base_url = base_url
        self.allowed_domains = allowed_domains or [urlparse(base_url).netloc.replace('www.', '')]
        self.crawl_subdomains = crawl_subdomains
        self.visited = set()
        self.queue = asyncio.Queue()
        self.max_concurrent = max_concurrent
        self.session = None

    async def is_valid(self, url):
        parsed = urlparse(url)
        if not parsed.netloc: return False
        
        domain = parsed.netloc.lower().replace('www.', '')
        
        is_allowed = False
        for allowed in self.allowed_domains:
            if domain == allowed:
                is_allowed = True
                break
            if self.crawl_subdomains and domain.endswith('.' + allowed):
                is_allowed = True
                break
        
        if not is_allowed:
            return False

        return (
            url not in self.visited and
            not any(ext in url.lower() for ext in [".pdf", ".jpg", ".png", ".zip", "/shop/", "/forum/"])
        )

    async def fetch(self, url):
        try:
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    return await response.text()
        except Exception as e:
            logger.error(f"Fetch error {url}: {e}")
        return None

    async def crawl_worker(self, article_queue):
        """Worker that fetches pages and identifies articles vs. links."""
        while True:
            url = await self.queue.get()
            if url in self.visited:
                self.queue.task_done()
                continue
            
            self.visited.add(url)
            html = await self.fetch(url)
            
            if html:
                soup = BeautifulSoup(html, 'html.parser')
                
                # Check if it's an article (Simple heuristic: has h1 and body text)
                body = soup.find('div', class_='article-body') or soup.find('article') or soup.find('main')
                if body and len(body.get_text()) > 500:
                    logger.info(f"Found Article: {url}")
                    await article_queue.put({"url": url, "html": html})
                
                # Find more links
                for a in soup.find_all('a', href=True):
                    next_url = urljoin(url, a['href'])
                    if await self.is_valid(next_url):
                        await self.queue.put(next_url)

            self.queue.task_done()

    async def start(self, article_queue, limit=100):
        """Starts the crawling process until limit is reached or queue is empty."""
        self.session = aiohttp.ClientSession(headers={"User-Agent": "SakhiHealthBot/2.0"})
        await self.queue.put(self.base_url)
        
        workers = [asyncio.create_task(self.crawl_worker(article_queue)) for _ in range(self.max_concurrent)]
        
        # Monitor progress
        while len(self.visited) < limit and not self.queue.empty():
            await asyncio.sleep(1)
            
        # Cleanup
        for w in workers:
            w.cancel()
        await self.session.close()

if __name__ == "__main__":
    # Test logic
    pass
