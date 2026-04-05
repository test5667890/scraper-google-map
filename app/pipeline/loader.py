import pandas as pd
from datetime import datetime
from pathlib import Path

def load_and_clean(csv_path):
    """
    Load scraper output CSV, standardize columns, clean data.
    Returns: cleaned pandas DataFrame
    """
    try:
        df = pd.read_csv(csv_path, encoding='utf-8-sig')
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return pd.DataFrame()

    # Clean string columns
    string_cols = ['business_name', 'category', 'address', 'phone', 'website', 'email']
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace({'nan': None, '': None, 'None': None})

    # Clean numeric columns
    if 'rating' in df.columns:
        df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0.0)

    if 'reviews_count' in df.columns:
        df['reviews_count'] = (
            pd.to_numeric(df['reviews_count'], errors='coerce')
            .fillna(0).astype(int)
        )

    # Add metadata columns
    df['scraped_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    df['email_status'] = 'pending'   # pending | found | not_found

    return df

def get_summary_stats(df):
    if df.empty:
        return {
            'total': 0, 'with_website': 0, 'with_email': 0,
            'with_phone': 0, 'avg_rating': 0, 'unique_categories': 0
        }

    return {
        'total':             len(df),
        'with_website':      int(df['website'].notna().sum()),
        'with_email':        int(df['email'].notna().sum()),
        'with_phone':        int(df['phone'].notna().sum()),
        'avg_rating':        round(float(df['rating'].mean()), 2)
                             if 'rating' in df.columns and len(df) > 0 else 0,
        'unique_categories': int(df['category'].nunique())
                             if 'category' in df.columns else 0
    }
