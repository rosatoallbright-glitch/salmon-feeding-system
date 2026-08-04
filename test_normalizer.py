import httpx
import asyncio
from bs4 import BeautifulSoup


async def test():
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
        r = await c.get(
            "https://tidenews.com.cn/news.html?id=3433125",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            },
        )
        html = r.text
    soup = BeautifulSoup(html, "lxml")
    body = soup.body
    if body:
        print("Body HTML length:", len(str(body)))
        print("Body text length:", len(body.get_text(strip=True)))
        for i, child in enumerate(body.children):
            s = str(child).strip()
            if s:
                print(f"Child {i}: {s[:300]}")
    print("---")
    for d in soup.find_all("div", id=True):
        tid = d.get("id")
        tlen = len(d.get_text(strip=True))
        print(f"div id={tid} text_len={tlen}")
    print("---")
    # Check for script tags that might contain data
    for script in soup.find_all("script"):
        text = script.get_text()
        if "三文鱼" in text or "salmon" in text.lower():
            print("Found content in script tag!")
            print(text[:500])


asyncio.run(test())
