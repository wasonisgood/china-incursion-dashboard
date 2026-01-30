from bs4 import BeautifulSoup
import json
import re

# Configuration
INPUT_FILE = 'crack.html'
OUTPUT_FILE = 'crawled_links.json'
BASE_URL = 'https://www.cga.gov.tw/GipOpen/wSite/'

def main():
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found.")
        return

    soup = BeautifulSoup(html_content, 'html.parser')
    
    events = []
    
    # Analyze the HTML structure from previous read_file output:
    # <a class="news-list" href="ct?xItem=..." ...>
    #   <span class="date">115/01/24</span>
    #   <span class="content">Title...</span>
    # </a>
    
    news_items = soup.find_all('a', class_='news-list')
    
    print(f"Found {len(news_items)} news items.")
    
    for item in news_items:
        # Extract Link
        href = item.get('href')
        if href:
            full_url = BASE_URL + href
        else:
            continue
            
        # Extract Date
        date_span = item.find('span', class_='date')
        if not date_span:
            continue
        roc_date = date_span.get_text(strip=True)
        
        # Extract Title
        # Title is in 'title' attribute of <a> or text content of <span class="content">
        title = item.get('title')
        if not title:
            content_span = item.find('span', class_='content')
            if content_span:
                title = content_span.get_text(strip=True)
        
        if roc_date and title:
            # Convert ROC Date (115/01/24) to ISO (2026-01-24)
            try:
                parts = roc_date.split('/')
                if len(parts) == 3:
                    year = int(parts[0]) + 1911
                    iso_date = f"{year}-{parts[1]}-{parts[2]}"
                    
                    events.append({
                        'date': iso_date,
                        'title': title,
                        'url': full_url
                    })
            except ValueError:
                print(f"Skipping invalid date format: {roc_date}")
                continue

    # Write JSON
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(events, f, ensure_ascii=False, indent=2)
        
    print(f"Successfully processed {len(events)} items into {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
