import json
import collections
from datetime import datetime
import difflib

# Configuration
INPUT_FILE = 'sorted_output.json'
LINKS_FILE = 'crawled_links.json'
TXT_OUTPUT = 'incursion_report.txt'
JS_OUTPUT = 'data.js'
INAUGURATION_DATE = '2024-05-20'

def main():
    # 1. Load Data
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found.")
        return

    try:
        with open(LINKS_FILE, 'r', encoding='utf-8') as f:
            links_data = json.load(f)
    except FileNotFoundError:
        print(f"Warning: {LINKS_FILE} not found. Links will be missing.")
        links_data = []

    # 2. Index Links Data for Matching
    # Strategy: Group links by date for faster lookup
    links_by_date = collections.defaultdict(list)
    for link_item in links_data:
        links_by_date[link_item['date']].append(link_item)

    processed_events = []
    
    # Keyword mappings
    locations_map = {
        '金門': 'Kinmen',
        '馬祖': 'Matsu',
        '東沙': 'Dongsha',
        '東引': 'Dongyin',
        '烏坵': 'Wuqiu',
        '澎湖': 'Penghu'
    }
    
    restricted_keywords = ['限制水域', '禁止水域', '禁限制水域']

    for event in data:
        event_date = event.get('date')
        if not event_date:
            continue
        
        desc = event.get('description', '')
        
        # --- Link Matching Logic ---
        url = None
        candidates = links_by_date.get(event_date)
        
        if candidates:
            if len(candidates) == 1:
                # Only one event on this day, assume match
                url = candidates[0]['url']
            else:
                # Multiple events, try fuzzy matching description with title
                best_ratio = 0
                best_match = None
                for cand in candidates:
                    ratio = difflib.SequenceMatcher(None, desc, cand['title']).ratio()
                    if ratio > best_ratio:
                        best_ratio = ratio
                        best_match = cand
                
                # Threshold for matching? Or just take best? 
                # Since the source might be the same, just slightly different text.
                if best_match:
                    url = best_match['url']
        
        # Identify Locations
        found_locations = []
        for k, v in locations_map.items():
            if k in desc:
                found_locations.append(k)
        
        # Identify Restricted Waters
        is_restricted = any(kw in desc for kw in restricted_keywords)
        
        # Determine Era
        era = 'new' if event_date >= INAUGURATION_DATE else 'old'

        processed_events.append({
            'date': event_date,
            'description': desc,
            'url': url,
            'locations': found_locations,
            'is_restricted': is_restricted,
            'era': era
        })

    # Statistics for Report (Keep the "Since Inauguration" focus for the text report as requested initially?)
    # The user asked for "New vs Old trend", so I will broaden the text report slightly or just keep it focused on the *request* which was specific to "After new president" for the text file?
    # User said: "I want to know ... after new president ... specific numbers ... write to TXT"
    # But then said: "Also want to know ... trend of new vs old" (implied for the web/general context).
    # I'll keep the TXT report focused on the "After" era to strictly satisfy "help me write [the numbers after new president] to TXT", 
    # but the Web Page will have the full comparison.
    
    # Filter for TXT report (Post-Inauguration)
    post_events = [e for e in processed_events if e['era'] == 'new']
    
    # Post-Era Stats
    total_post = len(post_events)
    restricted_post = sum(1 for e in post_events if e['is_restricted'])
    
    monthly_counts_post = collections.defaultdict(int)
    loc_counts_post = collections.defaultdict(int)
    
    for event in post_events:
        month = event['date'][:7]
        monthly_counts_post[month] += 1
        if not event['locations']:
            loc_counts_post['其他/未提及'] += 1
        else:
            for loc in event['locations']:
                loc_counts_post[loc] += 1

    # --- 1. Write TXT Report (Focus: Post-Inauguration) ---
    with open(TXT_OUTPUT, 'w', encoding='utf-8') as f:
        f.write(f"侵擾分析報告 (自新任總統上任 {INAUGURATION_DATE} 起)\n")
        f.write("========================================\n\n")
        
        f.write(f"總侵擾次數: {total_post}\n")
        f.write(f"涉及禁限制水域次數: {restricted_post}\n\n")
        
        f.write("每月侵擾統計:\n")
        for month, count in sorted(monthly_counts_post.items()):
            f.write(f"  {month}: {count} 次\n")
        
        f.write("\n地點統計:\n")
        for loc, count in sorted(loc_counts_post.items(), key=lambda item: item[1], reverse=True):
            f.write(f"  {loc}: {count} 次\n")

    # --- 2. Write JS Data (Full History for Web Comparison) ---
    # We need monthly stats for the ENTIRE timeline for the chart
    monthly_counts_all = collections.defaultdict(lambda: {'total': 0, 'new': 0, 'old': 0})
    
    # Determine the absolute start date for calculating averages/timeline
    if processed_events:
        start_date_str = min(e['date'] for e in processed_events)
    else:
        start_date_str = INAUGURATION_DATE

    for event in processed_events:
        month = event['date'][:7]
        monthly_counts_all[month]['total'] += 1
        monthly_counts_all[month][event['era']] += 1

    sorted_months_all = sorted(monthly_counts_all.items())
    
    # Calculate global location stats
    loc_counts_all = collections.defaultdict(int)
    for event in processed_events:
        if not event['locations']:
            loc_counts_all['其他/未提及'] += 1
        else:
            for loc in event['locations']:
                loc_counts_all[loc] += 1

    js_content = f"window.incursionData = {json.dumps({
        'meta': {
            'data_start': start_date_str,
            'inauguration': INAUGURATION_DATE
        },
        'stats': {
            'new_era': {
                'total': total_post,
                'restricted': restricted_post
            },
            'old_era': {
                'total': len(processed_events) - total_post,
                # We don't strictly need detailed old era stats for the summary boxes unless requested, 
                # but the chart will handle the trend.
            }
        },
        'timeline': [{'month': m, 'counts': c} for m, c in sorted_months_all],
        'locations': [{'name': l, 'count': c} for l, c in sorted(loc_counts_all.items(), key=lambda item: item[1], reverse=True)],
        'events': processed_events
    }, ensure_ascii=False, indent=2)};"
    
    with open(JS_OUTPUT, 'w', encoding='utf-8') as f:
        f.write(js_content)

    print(f"Analysis complete. Generated {TXT_OUTPUT} and {JS_OUTPUT}")

if __name__ == "__main__":
    main()
