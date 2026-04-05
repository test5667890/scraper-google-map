def apply_filters(df, filter_config):
    """
    filter_config = {
        'min_rating':        0.0,
        'require_website':   True,
        'require_phone':     False,
        'require_email':     False,
        'keywords_include':  ['software', 'tech'],
        'keywords_exclude':  ['restaurant', 'salon']
    }
    """
    if df.empty:
        return df, ["No data to filter."]

    original_count = len(df)
    filter_log = []

    # Filter 1: Rating
    min_rating = filter_config.get('min_rating', 0)
    if min_rating > 0:
        before = len(df)
        df = df[df['rating'] >= min_rating]
        filter_log.append(f"Rating >= {min_rating}: removed {before - len(df)}")

    # Filter 2: Website Required
    if filter_config.get('require_website', False):
        before = len(df)
        df = df[df['website'].notna()]
        filter_log.append(f"Has website: removed {before - len(df)}")

    # Filter 3: Phone Required
    if filter_config.get('require_phone', False):
        before = len(df)
        df = df[df['phone'].notna()]
        filter_log.append(f"Has phone: removed {before - len(df)}")

    # Filter 4: Email Required
    if filter_config.get('require_email', False):
        before = len(df)
        df = df[df['email'].notna()]
        filter_log.append(f"Has email: removed {before - len(df)}")

    # Filter 5: Include Keywords
    keywords_include = filter_config.get('keywords_include', [])
    if keywords_include:
        before = len(df)
        def include_check(row):
            text = (str(row.get('business_name','')) + ' ' +
                    str(row.get('category',''))).lower()
            return any(kw.lower() in text for kw in keywords_include)
        df = df[df.apply(include_check, axis=1)]
        filter_log.append(f"Include keywords: removed {before - len(df)}")

    # Filter 6: Exclude Keywords
    keywords_exclude = filter_config.get('keywords_exclude', [])
    if keywords_exclude:
        before = len(df)
        def exclude_check(row):
            text = (str(row.get('business_name','')) + ' ' +
                    str(row.get('category',''))).lower()
            return not any(kw.lower() in text for kw in keywords_exclude)
        df = df[df.apply(exclude_check, axis=1)]
        filter_log.append(f"Exclude keywords: removed {before - len(df)}")

    # Summary
    removed = original_count - len(df)
    filter_log.append(f"TOTAL: {original_count} -> {len(df)} ({removed} removed)")

    return df.reset_index(drop=True), filter_log

def get_available_categories(df):
    if 'category' in df.columns:
        return sorted(df['category'].dropna().unique().tolist())
    return []
