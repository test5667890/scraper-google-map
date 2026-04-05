import os
import pandas as pd

def export_excel(df, output_dir, timestamp):
    filename = f"leads_{timestamp}.xlsx"
    filepath = os.path.join(output_dir, filename)

    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        # Sheet 1: All Leads
        df.to_excel(writer, sheet_name='All Leads', index=False)

        # Sheet 2: Leads With Emails
        if 'email' in df.columns:
            df_email = df[df['email'].notna()]
            df_email.to_excel(writer, sheet_name='With Emails', index=False)

        # Sheet 3: Summary Statistics
        summary = pd.DataFrame({
            'Metric': ['Total', 'With Emails', 'With Phone',
                       'With Website', 'Avg Rating'],
            'Value':  [
                len(df),
                df['email'].notna().sum() if 'email' in df.columns else 0,
                df['phone'].notna().sum() if 'phone' in df.columns else 0,
                df['website'].notna().sum() if 'website' in df.columns else 0,
                round(df['rating'].mean(), 2) if 'rating' in df.columns else 0
            ]
        })
        summary.to_excel(writer, sheet_name='Summary', index=False)

        # Auto-fit column widths
        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            for column in ws.columns:
                max_len = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_len:
                            max_len = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_len + 2)
                ws.column_dimensions[column_letter].width = min(adjusted_width, 50)

    return filepath
