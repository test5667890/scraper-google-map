import smtplib
import random
import time
import os
import json
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from app.pipeline import task_manager

SENT_LOG_FILE = 'data/sent_log.json'

def load_sent_log():
    if os.path.exists(SENT_LOG_FILE):
        try:
            with open(SENT_LOG_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_sent_log(log):
    with open(SENT_LOG_FILE, 'w') as f:
        json.dump(log, f, indent=2)

def match_position(category, positions):
    cat = category.lower()
    if any(kw in cat for kw in ['ai', 'machine learning', 'artificial']):
        return 'Junior AI Engineer'
    elif any(kw in cat for kw in ['cloud', 'devops', 'infrastructure']):
        return 'Junior DevOps Engineer'
    elif any(kw in cat for kw in ['data', 'analytics', 'intelligence']):
        return 'Junior Data Engineer'
    elif any(kw in cat for kw in ['mobile', 'android', 'ios', 'app']):
        return 'Junior Mobile Developer'
    else:
        # Default or pick first from positions
        if positions:
            for p in positions:
                if p.lower() in cat:
                    return p
            return positions[0]
        return 'Junior Python Developer'

def send_bulk_emails(task_id, df_leads, sender_config, resume_path):
    total  = len(df_leads)
    sent   = 0
    failed = 0
    skipped = 0

    sent_log = load_sent_log()

    task_manager.update_task(task_id, status='running', progress=0, message='Connecting to SMTP server...')

    try:
        server = smtplib.SMTP(sender_config['smtp_host'], sender_config['smtp_port'])
        server.ehlo()
        server.starttls()
        server.login(sender_config['sender_email'], sender_config['smtp_password'])
        task_manager.update_task(task_id, progress=5, message=f'Connected! Processing {total} leads...')
    except Exception as e:
        task_manager.update_task(task_id, status='failed', error=f'SMTP connection failed: {str(e)}')
        return

    for index, row in df_leads.iterrows():
        email_addr = row.get('email')
        if not email_addr:
            skipped += 1
            continue

        # Deduplication check
        if email_addr in sent_log:
            skipped += 1
            task_manager.update_task(task_id, message=f'⏩ Skipped (already sent): {email_addr}')
            continue

        position = match_position(row.get('category', ''), sender_config.get('positions', []))

        subject = sender_config['subject_template'].format(
            position=position,
            company_name=row['business_name']
        )
        body = sender_config['email_template'].format(
            company_name=row['business_name'],
            position=position,
            sender_name=sender_config['sender_name']
        )

        try:
            msg = MIMEMultipart()
            msg['From'] = f"{sender_config['sender_name']} <{sender_config['sender_email']}>"
            msg['To'] = email_addr
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            if resume_path and os.path.exists(resume_path):
                with open(resume_path, 'rb') as f:
                    attachment = MIMEApplication(f.read(), Name=os.path.basename(resume_path))
                attachment['Content-Disposition'] = f'attachment; filename="{os.path.basename(resume_path)}"'
                msg.attach(attachment)

            server.send_message(msg)
            sent += 1

            # Update sent log
            sent_log[email_addr] = {
                'sent_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'company_name': row['business_name'],
                'position': position,
                'status': 'sent'
            }
            save_sent_log(sent_log)

            progress = int((sent + failed + skipped) / total * 100)
            task_manager.update_task(task_id, progress=progress, message=f'✅ Sent: {row["business_name"]} -> {email_addr}')

        except Exception as e:
            failed += 1
            task_manager.update_task(task_id, message=f'❌ Failed: {email_addr} - {str(e)}')

        delay = sender_config.get('delay_seconds', 30)
        time.sleep(max(1, delay + random.uniform(-2, 2)))

    server.quit()
    task_manager.update_task(task_id, status='completed', progress=100, message=f'Outreach complete! ✅ Sent: {sent} | ❌ Failed: {failed} | ⏩ Skipped: {skipped}', result={'sent': sent, 'failed': failed, 'skipped': skipped, 'total': total})
