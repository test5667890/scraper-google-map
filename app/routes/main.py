import os
import json
import yaml
import pandas as pd
from flask import Blueprint, request, redirect, url_for, flash, jsonify
from app.pipeline import task_manager

main_bp = Blueprint('main', __name__)

def load_settings():
    with open('config/settings.yaml', 'r') as f:
        return yaml.safe_load(f)

def save_settings(settings):
    with open('config/settings.yaml', 'w') as f:
        yaml.dump(settings, f, default_flow_style=False)

def get_latest_stats():
    processed_dir = 'data/processed'
    files = [f for f in os.listdir(processed_dir) if f.endswith('.json')]
    if not files:
        return {'total': 0, 'with_email': 0, 'with_website': 0, 'avg_rating': 0, 'categories': {}, 'rating_distribution': {}}

    latest_file = max([os.path.join(processed_dir, f) for f in files], key=os.path.getmtime)
    with open(latest_file, 'r') as f:
        data = json.load(f)

    if not data:
        return {'total': 0, 'with_email': 0, 'with_website': 0, 'avg_rating': 0, 'categories': {}, 'rating_distribution': {}}

    df = pd.DataFrame(data)

    from app.pipeline.loader import get_summary_stats
    stats = get_summary_stats(df)

    stats['categories'] = df['category'].value_counts().head(10).to_dict()
    stats['rating_distribution'] = {
        '5_star':  len(df[df['rating'] >= 4.5]),
        '4_star':  len(df[(df['rating'] >= 3.5) & (df['rating'] < 4.5)]),
        '3_star':  len(df[(df['rating'] >= 2.5) & (df['rating'] < 3.5)]),
        'below_3': len(df[df['rating'] < 2.5])
    }
    return stats

@main_bp.route('/')
def index():
    stats = get_latest_stats()
    # Get last 5 tasks
    recent_tasks = []
    for tid in list(task_manager.task_store.keys())[-5:]:
        recent_tasks.append(task_manager.get_task_as_dict(tid))

    return render_template('index.html', title='Dashboard', stats=stats, recent_tasks=recent_tasks)

@main_bp.route('/scraper')
def scraper_page():
    settings = load_settings()
    return render_template('scraper.html', title='Scraper', settings=settings)

@main_bp.route('/results')
def results_page():
    processed_dir = 'data/processed'
    sessions = {}
    if os.path.exists('data/sessions.json'):
        with open('data/sessions.json', 'r') as f:
            try:
                sessions = json.load(f)
            except:
                sessions = {}
    return render_template('results.html', title='Results', sessions=sessions)

@main_bp.route('/outreach')
def outreach_page():
    settings = load_settings()
    # Count leads with emails from latest processed file
    stats = get_latest_stats()
    return render_template('outreach.html', title='Outreach', settings=settings, email_leads=stats['with_email'], total_leads=stats['total'])

@main_bp.route('/settings', methods=['GET', 'POST'])
def settings_page():
    if request.method == 'POST':
        settings = load_settings()

        # Update search
        settings['search']['default_location'] = request.form.get('default_location')
        settings['search']['max_results_per_query'] = int(request.form.get('max_results', 50))
        settings['search']['scroll_delay_ms'] = int(request.form.get('scroll_delay', 1000))

        # Update outreach
        settings['outreach']['sender_name'] = request.form.get('sender_name')
        settings['outreach']['sender_email'] = request.form.get('sender_email')
        settings['outreach']['smtp_host'] = request.form.get('smtp_host')
        settings['outreach']['smtp_port'] = int(request.form.get('smtp_port', 587))

        positions_raw = request.form.get('positions', '')
        settings['outreach']['positions'] = [p.strip() for p in positions_raw.split('\n') if p.strip()]

        # Update advanced
        settings['email_mining']['max_workers'] = int(request.form.get('miner_workers', 5))
        settings['email_mining']['timeout_seconds'] = int(request.form.get('miner_timeout', 8))
        settings['app']['results_per_page'] = int(request.form.get('results_per_page', 50))

        save_settings(settings)
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('main.settings_page'))

    settings = load_settings()
    return render_template('settings.html', title='Settings', settings=settings)

# Helper function to render template with title
from flask import render_template as flask_render_template
def render_template(*args, **kwargs):
    return flask_render_template(*args, **kwargs)
