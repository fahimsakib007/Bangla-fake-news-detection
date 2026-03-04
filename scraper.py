import requests
from bs4 import BeautifulSoup

def scrape_articles(url: str, css_selector: str | None = None) -> list[dict[str, str]]:
    # This header makes the website think you are a real person using Chrome, not a robot
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        articles: list[dict[str, str]] = []

        if css_selector:
            links = soup.select(css_selector)
        else:
            links = soup.find_all('a')

        for link in links:
            article_url = link.get('href')
            article_title = link.get('title') or link.get('aria-label') or link.get_text().strip()

            if article_url and article_title:
                article_url = str(article_url)
                article_title = str(article_title)
                # Filter out short/garbage links
                if len(article_title.split()) > 3:
                    
                    if article_url.startswith("/"):
                        article_url = url.rstrip('/') + article_url
                        
                    # Avoid duplicates based on URL
                    if not any(a['url'] == article_url for a in articles):
                        articles.append({'url': article_url, 'title': article_title})

        max_articles = 15
        while len(articles) > max_articles:
            articles.pop()
        return articles
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        empty: list[dict[str, str]] = []
        return empty

def scrape_bangla_news():
    print("Scraping news...")
    
    prothom_alo = scrape_articles("https://www.prothomalo.com")
    jugantor = scrape_articles("https://www.jugantor.com")
    bd_protidin = scrape_articles("https://www.bd-pratidin.com")

    # Combine them all
    all_articles = prothom_alo + jugantor + bd_protidin
    return all_articles

def scrape_single_article_text(url):
    """Visits a specific article URL and extracts all paragraph texts."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # News articles usually store their main text inside <p> tags
        paragraphs = soup.find_all('p')
        
        # Extract text, filter out short UI elements/menus (less than 30 chars)
        text_blocks = [p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 30]
        
        # Join it all together into one big article string
        full_text = "\n\n".join(text_blocks)
        
        return full_text
    except Exception as e:
        print(f"Error extracting full text from {url}: {e}")
        return ""