def remove_duplicates(df):
    """
    Remove duplicates using multiple strategies:
    1. Exact duplicate rows
    2. Same phone number
    3. Same business name + similar address
    """
    if df.empty:
        return df

    before = len(df)
    dedup_log = []

    # Strategy 1: Exact duplicate rows
    df = df.drop_duplicates()
    dedup_log.append(f"Exact duplicates removed: {before - len(df)}")

    # Strategy 2: Same non-null phone number
    before2 = len(df)
    phone_dupes = df[df['phone'].notna()].duplicated(subset=['phone'], keep='first')
    df = df[~phone_dupes | df['phone'].isna()]
    dedup_log.append(f"Phone duplicates removed: {before2 - len(df)}")

    # Strategy 3: Same business_name + address (case-insensitive)
    before3 = len(df)
    df['_name_lower']    = df['business_name'].astype(str).str.lower().str.strip()
    df['_address_lower'] = df['address'].astype(str).str.lower().str.strip()
    df = df.drop_duplicates(subset=['_name_lower', '_address_lower'], keep='first')
    df = df.drop(columns=['_name_lower', '_address_lower'])
    dedup_log.append(f"Name+Address duplicates removed: {before3 - len(df)}")

    return df.reset_index(drop=True)
