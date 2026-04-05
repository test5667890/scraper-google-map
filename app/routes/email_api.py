import os
import smtplib
from flask import Blueprint, request, jsonify
from app.outreach import email_sender
from app.pipeline import task_manager
import json
import pandas as pd
from werkzeug.utils import secure_filename

email_api_bp = Blueprint('email_api', __name__)

@email_api_bp.route('/upload-resume', methods=['POST'])
def upload_resume():
    file = request.files.get('resume')
    if not file or not file.filename.endswith('.pdf'):
        return jsonify({'error': 'PDF files only'}), 400
    filename = secure_filename(file.filename)
    upload_path = os.path.join('uploads', filename)
    file.save(upload_path)
    return jsonify({'success': True, 'resume_path': upload_path})

@email_api_bp.route('/test', methods=['POST'])
def test_email():
    config = request.json
    try:
        server = smtplib.SMTP(config['smtp_host'], config['smtp_port'])
        server.ehlo()
        server.starttls()
        server.login(config['sender_email'], config['smtp_password'])

        # Send test email
        msg = f"Subject: SMTP Test\n\nThis is a test email from MapLeads."
        server.sendmail(config['sender_email'], config['sender_email'], msg)
        server.quit()
        return jsonify({'success': True, 'message': 'Test email sent!'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@email_api_bp.route('/send', methods=['POST'])
def send_emails():
    config = request.json
    file_id = config.get('file_id')

    # Load data
    processed_dir = 'data/processed'
    if file_id:
        file_path = os.path.join(processed_dir, f"processed_{file_id}.json")
    else:
        # Load latest
        files = [f for f in os.listdir(processed_dir) if f.endswith('.json')]
        if not files: return jsonify({"error": "No leads found"}), 404
        file_path = max([os.path.join(processed_dir, f) for f in files], key=os.path.getmtime)

    with open(file_path, 'r') as f:
        data = json.load(f)

    df = pd.DataFrame(data)
    # Only leads with emails
    df_leads = df[df['email'].notna()]
    if df_leads.empty:
        return jsonify({"success": False, "error": "No leads with emails found"}), 400

    task_id = task_manager.create_task('Email Outreach')

    task_manager.run_in_background(
        email_sender.send_bulk_emails,
        task_id,
        df_leads,
        config,
        config.get('resume_path')
    )

    return jsonify({
        'success': True,
        'task_id': task_id,
        'total_emails': len(df_leads)
    })

@email_api_bp.route('/preview', methods=['GET'])
def preview_email():
    company_name = request.args.get('company_name', 'TechSoft')
    position = request.args.get('position', 'Junior Python Developer')
    sender_name = request.args.get('sender_name', 'Ali')
    template = request.args.get('template', 'Dear {company_name}, I am interested in {position}. Best, {sender_name}.')

    try:
        rendered = template.format(
            company_name=company_name,
            position=position,
            sender_name=sender_name
        )
        return jsonify({'preview': rendered})
    except Exception as e:
        return jsonify({'error': str(e)}), 400
