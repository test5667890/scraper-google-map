import os
import pandas as pd

def export_csv(df, output_dir, timestamp):
    filename = f"leads_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)

    df.to_csv(
        filepath,
        index=False,
        encoding='utf-8-sig'
    )
    return filepath
