import os
import json
import uuid
import pandas as pd
from flask import Blueprint, request, jsonify, send_file
from app.pipeline import loader, filter
from app.exporters import csv_exporter, excel_exporter
from datetime import datetime

results_api_bp = Blueprint('results_api', __name__)

def load_processed_file(file_id=None):
    processed_dir = 'data/processed'
    if file_id:
        file_path = os.path.join(processed_dir, f"processed_{file_id}.json")
        if not os.path.exists(file_path):
            # Check session map
            if os.path.exists('data/sessions.json'):
                with open('data/sessions.json', 'r') as f:
                    sessions = json.load(f)
                    if file_id in sessions:
                        file_path = sessions[file_id]['file']
    else:
        # Load latest
        files = [f for f in os.listdir(processed_dir) if f.endswith('.json')]
        if not files: return pd.DataFrame()
        file_path = max([os.path.join(processed_dir, f) for f in files], key=os.path.getmtime)

    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            data = json.load(f)
            return pd.DataFrame(data)
    return pd.DataFrame()

@results_api_bp.route('/data', methods=['GET'])
def get_results():
    file_id = request.args.get('file_id')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))
    search = request.args.get('search', '').lower()
    category = request.args.get('category', 'all')
    has_email = request.args.get('has_email', 'all')

    df = load_processed_file(file_id)
    if df.empty:
        return jsonify({"data": [], "total": 0, "page": 1, "total_pages": 0})

    # Filtering
    if search:
        df = df[df['business_name'].astype(str).str.lower().str.contains(search)]

    if category != 'all':
        df = df[df['category'] == category]

    if has_email == 'has_email':
        df = df[df['email'].notna()]
    elif has_email == 'no_email':
        df = df[df['email'].isna()]

    total = len(df)
    total_pages = (total // per_page) + (1 if total % per_page > 0 else 0)

    # Pagination
    start = (page - 1) * per_page
    end = start + per_page
    page_data = df.iloc[start:end]

    return jsonify({
        "data":        page_data.to_dict(orient='records'),
        "total":       total,
        "page":        page,
        "per_page":    per_page,
        "total_pages": total_pages
    })

@results_api_bp.route('/stats', methods=['GET'])
def get_stats():
    df = load_processed_file()
    if df.empty:
        return jsonify({'total': 0})

    stats = loader.get_summary_stats(df)
    stats['categories'] = df['category'].value_counts().head(10).to_dict()
    stats['rating_distribution'] = {
        '5_star':  len(df[df['rating'] >= 4.5]),
        '4_star':  len(df[(df['rating'] >= 3.5) & (df['rating'] < 4.5)]),
        '3_star':  len(df[(df['rating'] >= 2.5) & (df['rating'] < 3.5)]),
        'below_3': len(df[df['rating'] < 2.5])
    }
    return jsonify(stats)

@results_api_bp.route('/export', methods=['GET'])
def export_results():
    format = request.args.get('format', 'csv')
    file_id = request.args.get('file_id')
    only_emails = request.args.get('only_emails') == 'true'

    df = load_processed_file(file_id)
    if df.empty:
        return jsonify({"error": "No data found"}), 404

    if only_emails:
        df = df[df['email'].notna()]

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    export_dir = 'data/exports'
    os.makedirs(export_dir, exist_ok=True)

    if format == 'csv':
        filepath = csv_exporter.export_csv(df, export_dir, timestamp)
        return send_file(os.path.abspath(filepath), as_attachment=True)
    elif format == 'excel':
        filepath = excel_exporter.export_excel(df, export_dir, timestamp)
        return send_file(os.path.abspath(filepath), as_attachment=True)
    elif format == 'json':
        return jsonify(df.to_dict(orient='records'))

    return jsonify({"error": "Invalid format"}), 400

@results_api_bp.route('/upload-csv', methods=['POST'])
def upload_csv():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "No selected file"}), 400

    if file and file.filename.endswith('.csv'):
        filename = f"upload_{uuid.uuid4().hex}.csv"
        filepath = os.path.join('uploads', filename)
        file.save(filepath)

        # Load and clean
        df = loader.load_and_clean(filepath)
        if df.empty:
            return jsonify({"success": False, "error": "Invalid or empty CSV"}), 400

        task_id = f"upload_{uuid.uuid4().hex[:8]}"
        processed_file = f"data/processed/processed_{task_id}.json"
        df.to_json(processed_file, orient='records', indent=2)

        # Session entry
        session_file = 'data/sessions.json'
        sessions = {}
        if os.path.exists(session_file):
            try:
                with open(session_file, 'r') as f:
                    sessions = json.load(f)
            except: pass

        sessions[task_id] = {
            'label': f"Upload_{file.filename}",
            'total': len(df),
            'with_emails': int(df['email'].notna().sum()) if 'email' in df.columns else 0,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'file': processed_file
        }

        with open(session_file, 'w') as f:
            json.dump(sessions, f, indent=2)

        return jsonify({"success": True, "task_id": task_id, "message": "CSV uploaded and processed."})

    return jsonify({"success": False, "error": "Only CSV files allowed"}), 400
