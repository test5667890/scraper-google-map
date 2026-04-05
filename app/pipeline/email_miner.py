import requests
from bs4 import BeautifulSoup
import re
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from fake_useragent import UserAgent
from app.pipeline import task_manager

EMAIL_REGEX = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'

EMAIL_BLACKLIST = [
    'noreply', 'no-reply', 'donotreply', 'example.com',
    'test.com', 'domain.com', 'sentry', 'wixpress',
    '.png', '.jpg', '.gif', '.svg', '.webp'
]

PRIORITY_PREFIXES = [
    'hr', 'careers', 'hiring', 'jobs', 'talent', 'recruit',
    'info', 'hello', 'contact', 'admin', 'support'
]

PAGES_TO_CRAWL = ['/', '/contact', '/contact-us', '/about',
                  '/about-us', '/team', '/careers', '/hire']

def is_valid_email(email):
    email_lower = email.lower()
    for blocked in EMAIL_BLACKLIST:
        if blocked in email_lower:
            return False
    parts = email.split('@')
    if len(parts) != 2:
        return False
    if '.' not in parts[1]:
        return False
    if len(parts[1]) < 4:
        return False
    return True

def get_priority_score(email):
    prefix = email.split('@')[0].lower()
    for i, p in enumerate(PRIORITY_PREFIXES):
        if prefix.startswith(p):
            return i
    return 999

def extract_emails_from_html(html):
    emails = set()
    emails.update(re.findall(EMAIL_REGEX, html))

    try:
        soup = BeautifulSoup(html, 'html.parser')
        for a in soup.find_all('a', href=True):
            if a['href'].startswith('mailto:'):
                email = a['href'].replace('mailto:','').split('?')[0].strip()
                if email:
                    emails.add(email)
    except:
        pass

    return [e for e in emails if is_valid_email(e)]

def mine_single_website(website_url, timeout=8):
    if not website_url or not website_url.startswith('http'):
        return None

    ua = UserAgent()
    all_emails = []

    # Standardise website URL
    base_url = website_url.rstrip('/')

    for page_path in PAGES_TO_CRAWL:
        try:
            url = base_url + page_path
            headers = {
                'User-Agent': ua.random,
                'Accept': 'text/html,*/*',
                'Accept-Language': 'en-US,en;q=0.9'
            }
            resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            if resp.status_code == 200:
                extracted = extract_emails_from_html(resp.text)
                all_emails.extend(extracted)
                if extracted:
                    # If we found emails on a page, we might not need to crawl all others,
                    # but let's at least check homepage and contact.
                    if page_path in ['/', '/contact', '/contact-us']:
                        pass
        except:
            continue

        time.sleep(random.uniform(0.1, 0.3))

    unique = list(set(all_emails))
    if not unique:
        return None
    unique.sort(key=get_priority_score)
    return unique[0]

def run_email_mining(task_id, df, max_workers=5):
    task_manager.update_task(task_id, status='running', progress=0, message='Starting email extraction...')

    if df.empty:
        task_manager.update_task(task_id, status='completed', progress=100, message='No data to mine.')
        return df

    needs_mining = df[df['website'].notna() & df['email'].isna()].copy()
    total = len(needs_mining)

    if total == 0:
        task_manager.update_task(task_id, status='completed', progress=100, message='No new websites to mine.')
        return df

    task_manager.update_task(task_id, message=f'Mining emails from {total} websites (parallel, {max_workers} threads)...')

    completed = 0
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {
            executor.submit(mine_single_website, row['website']): idx
            for idx, row in needs_mining.iterrows()
        }

        for future in as_completed(future_to_index):
            idx = future_to_index[future]
            completed += 1
            progress = int((completed / total) * 100)

            try:
                email = future.result()
                results[idx] = email
                msg = f"✅ {email}" if email else "❌ not found"
            except Exception as e:
                results[idx] = None
                msg = f"❌ error: {str(e)}"

            task_manager.update_task(task_id, progress=progress, message=f"[{completed}/{total}] {needs_mining.at[idx,'business_name']} -> {msg}")

    for idx, email in results.items():
        df.at[idx, 'email'] = email
        df.at[idx, 'email_status'] = 'found' if email else 'not_found'

    found = df['email'].notna().sum()
    task_manager.update_task(task_id, status='completed', progress=100, message=f'Email mining complete! Found {found} emails.', result={'emails_found': int(found)})

    return df
