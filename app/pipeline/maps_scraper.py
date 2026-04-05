import csv
import time
import re
import os
import random
import urllib.parse
from playwright.sync_api import sync_playwright
from app.pipeline import task_manager

def dismiss_consent_popups(page):
    consent_selectors = [
        'button[aria-label="Accept all"]',
        'button[aria-label="I agree"]',
        'button[jsname="higCR"]',
        'form[action*="consent"] button:first-child'
    ]
    for selector in consent_selectors:
        try:
            btn = page.locator(selector)
            if btn.count() > 0:
                btn.first.click()
                page.wait_for_timeout(1000)
                return True
        except:
            continue
    return False

def extract_coords_from_url(url):
    lat_match = re.search(r'!3d(-?\d+\.\d+)', url)
    lng_match = re.search(r'!4d(-?\d+\.\d+)', url)
    lat = float(lat_match.group(1)) if lat_match else None
    lng = float(lng_match.group(1)) if lng_match else None
    return lat, lng

def extract_number_from_string(text):
    if not text:
        return 0
    cleaned = re.sub(r'[^\d]', '', text.split('review')[0])
    return int(cleaned) if cleaned else 0

def save_to_csv(businesses, filepath):
    if not businesses:
        return
    fieldnames = [
        'business_name', 'category', 'address', 'phone',
        'website', 'email', 'rating', 'reviews_count',
        'google_maps_url', 'latitude', 'longitude'
    ]
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(businesses)

def extract_listing_details(page, listing, idx):
    try:
        listing.click()
        page.wait_for_timeout(1500)

        # Name
        name_selectors = ['h1.DUwDvf', 'h1.fontHeadlineLarge']
        business_name = ''
        for sel in name_selectors:
            el = page.locator(sel).first
            if el.count() > 0:
                business_name = el.inner_text()
                break

        # Category
        cat_selectors = ['button.DkEaL', 'span.fontBodyMedium > span > button']
        category = ''
        for sel in cat_selectors:
            el = page.locator(sel).first
            if el.count() > 0:
                category = el.inner_text()
                break

        # Rating
        rating_el = page.locator('div.F7nice span[aria-hidden="true"]').first
        rating_text = rating_el.inner_text() if rating_el.count() > 0 else '0'
        rating = float(rating_text.replace(',', '.')) if rating_text else 0.0

        # Reviews
        reviews_el = page.locator('div.F7nice span[aria-label*="review"]').first
        reviews_text = reviews_el.get_attribute('aria-label') if reviews_el.count() > 0 else '0'
        reviews_count = extract_number_from_string(reviews_text)

        # Address
        addr_el = page.locator('button[data-item-id="address"]').first
        address = addr_el.inner_text() if addr_el.count() > 0 else ''

        # Phone
        phone_el = page.locator('button[data-item-id^="phone"]').first
        phone = phone_el.inner_text() if phone_el.count() > 0 else ''

        # Website
        web_el = page.locator('a[data-item-id="authority"]').first
        website = web_el.get_attribute('href') if web_el.count() > 0 else ''

        current_url = page.url
        lat, lng = extract_coords_from_url(current_url)

        return {
            'business_name':   business_name.strip(),
            'category':        category.strip(),
            'address':         address.strip(),
            'phone':           phone.strip(),
            'website':         website.strip(),
            'email':           '',
            'rating':          rating,
            'reviews_count':   reviews_count,
            'google_maps_url': current_url,
            'latitude':        lat,
            'longitude':       lng,
        }
    except Exception as e:
        return None

def scrape_single_query(page, search_term, max_results, task_id):
    search_url = f"https://www.google.com/maps/search/{urllib.parse.quote(search_term)}"
    page.goto(search_url, wait_until='domcontentloaded', timeout=30000)
    page.wait_for_timeout(2000)

    dismiss_consent_popups(page)

    results_panel = page.locator('div[role="feed"]')

    previous_count = 0
    no_new_results_streak = 0

    while True:
        if results_panel.count() > 0:
            results_panel.evaluate("el => el.scrollBy(0, 1000)")
        else:
            page.mouse.wheel(0, 1000)

        page.wait_for_timeout(random.randint(800, 1400))

        listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
        if not listings:
            listings = page.locator('div.m67qEc').all() # Fallback

        current_count = len(listings)
        if current_count >= max_results:
            break
        if current_count == previous_count:
            no_new_results_streak += 1
            if no_new_results_streak >= 4:
                break
        else:
            no_new_results_streak = 0
        previous_count = current_count
        task_manager.update_task(task_id, message=f'Loaded {current_count} listings for "{search_term}"...')

    businesses = []
    listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
    if not listings:
        listings = page.locator('div.m67qEc').all()

    for idx, listing in enumerate(listings[:max_results]):
        business = extract_listing_details(page, listing, idx)
        if business:
            businesses.append(business)
        page.wait_for_timeout(random.randint(300, 700))

    return businesses

def run_maps_scraper(task_id, queries, location, max_results_per_query, headless, slow_mo=0):
    try:
        task_manager.update_task(task_id, status='running', progress=2, message='Launching browser...')
        all_businesses = []
        results_file = f"data/results/results_{task_id}.csv"

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=headless, slow_mo=slow_mo, args=['--no-sandbox', '--disable-dev-shm-usage'])
            context = browser.new_context(viewport={'width': 1280, 'height': 800}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36')
            page = context.new_page()

            total_queries = len(queries)
            for query_index, query in enumerate(queries):
                search_term = f"{query} {location}"
                query_progress_start = int((query_index / total_queries) * 90)
                task_manager.update_task(task_id, progress=query_progress_start, message=f'Query {query_index+1}/{total_queries}: "{search_term}"')

                try:
                    businesses = scrape_single_query(page, search_term, max_results_per_query, task_id)
                    all_businesses.extend(businesses)

                    # Incremental save
                    save_to_csv(all_businesses, results_file)
                    task_manager.update_task(task_id, message=f'Found {len(businesses)} results for "{query}". Total unique so far: {len(all_businesses)}')
                except Exception as e:
                    task_manager.update_task(task_id, message=f'Warning: Query "{query}" failed - {str(e)}')

            browser.close()

        # Deduplicate
        seen = set()
        unique_businesses = []
        for b in all_businesses:
            key = (b['business_name'].lower(), b['address'].lower())
            if key not in seen:
                seen.add(key)
                unique_businesses.append(b)

        save_to_csv(unique_businesses, results_file)
        task_manager.update_task(task_id, status='completed', progress=100, message=f'Scraping done! {len(unique_businesses)} unique businesses saved.', result={'results_file': results_file, 'count': len(unique_businesses)})
    except Exception as e:
        task_manager.update_task(task_id, status='failed', error=str(e), message=f'Critical failure: {str(e)}')
    finally:
        task_manager.set_scraper_running(False)
