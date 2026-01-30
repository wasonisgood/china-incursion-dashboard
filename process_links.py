import json
import re

INPUT_FILE = 'raw_links.txt'
OUTPUT_FILE = 'crawled_links.json'

def main():
    events = []
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line: continue
        
        # Regex to extract Date, Title, Link
        # Format: Date: 115/01/24, Title: ..., Link: ...
        match = re.match(r'Date: (\d+/\d+/\d+), Title: (.*?), Link: (.*)', line)
        
        if match:
            roc_date = match.group(1)
            title = match.group(2).strip()
            link = match.group(3).strip()
            
            # Convert Date: 115/01/24 -> 2026-01-24
            parts = roc_date.split('/')
            year = int(parts[0]) + 1911
            iso_date = f"{year}-{parts[1]}-{parts[2]}"
            
            events.append({
                'date': iso_date,
                'title': title,
                'url': link
            })
            
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(events, f, ensure_ascii=False, indent=2)
        
    print(f"Processed {len(events)} links into {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
