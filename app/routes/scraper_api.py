import os
import json
import uuid
import datetime
from flask import Blueprint, request, jsonify, Response
from app.pipeline import task_manager, maps_scraper, loader, filter, deduplicator, email_miner

scraper_api_bp = Blueprint('scraper_api', __name__)

@scraper_api_bp.route('/start', methods=['POST'])
def start_scraping():
    data = request.json
    queries = data.get('queries', [])
    location = data.get('location', '')
    max_results = int(data.get('max_results', 50))
    headless = data.get('headless', True)

    if not queries or not location:
        return jsonify({"success": False, "error": "Queries and location are required"}), 400

    if task_manager.is_scraper_running():
        return jsonify({"success": False, "error": "A scraping task is already running. Please wait."}), 429

    task_manager.set_scraper_running(True)
    task_id = task_manager.create_task('Google Maps Scraping')

    task_manager.run_in_background(
        maps_scraper.run_maps_scraper,
        task_id,
        queries,
        location,
        max_results,
        headless
    )

    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": f"Scraping {len(queries)} queries in background"
    })

@scraper_api_bp.route('/status/<task_id>', methods=['GET'])
def get_status(task_id):
    task = task_manager.get_task_as_dict(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(task)

@scraper_api_bp.route('/stream/<task_id>', methods=['GET'])
def stream_progress(task_id):
    def generate():
        while True:
            task = task_manager.get_task_as_dict(task_id)
            if task:
                yield f"data: {json.dumps(task)}\n\n"
                if task['status'] in ['completed', 'failed']:
                    break
            import time
            time.sleep(1)

    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'}
    )

def run_full_pipeline(task_id, results_file, filter_config, mine_emails):
    try:
        # A: Load & clean
        task_manager.update_task(task_id, progress=10, message='Loading CSV...')
        df = loader.load_and_clean(results_file)
        if df.empty:
            raise Exception("Loaded CSV is empty or invalid.")

        # B: Deduplicate
        task_manager.update_task(task_id, progress=25, message='Removing duplicates...')
        df = deduplicator.remove_duplicates(df)

        # C: Filter
        task_manager.update_task(task_id, progress=40, message='Applying filters...')
        df, filter_log = filter.apply_filters(df, filter_config)

        # D: Mine emails (optional)
        if mine_emails:
            task_manager.update_task(task_id, progress=55, message='Mining emails...')
            df = email_miner.run_email_mining(task_id, df)

        # E: Save as JSON
        task_manager.update_task(task_id, progress=95, message='Saving results...')
        processed_file = f"data/processed/processed_{task_id}.json"
        df.to_json(processed_file, orient='records', indent=2)

        stats = loader.get_summary_stats(df)

        # Save to session log
        session_file = 'data/sessions.json'
        sessions = {}
        if os.path.exists(session_file):
            try:
                with open(session_file, 'r') as f:
                    sessions = json.load(f)
            except:
                pass

        sessions[task_id] = {
            'label': f"Scrape_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'total': stats['total'],
            'with_emails': stats['with_email'],
            'created_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'file': processed_file
        }

        with open(session_file, 'w') as f:
            json.dump(sessions, f, indent=2)

        task_manager.update_task(task_id,
            status='completed', progress=100,
            message=f'Pipeline complete! {stats["total"]} leads ready.',
            result={
                'processed_file': processed_file,
                'stats':          stats,
                'filter_log':     filter_log
            }
        )
    except Exception as e:
        task_manager.update_task(task_id, status='failed', error=str(e), message=f"Pipeline error: {str(e)}")

@scraper_api_bp.route('/process/<task_id>', methods=['POST'])
def process_results(task_id):
    data = request.json
    filter_config = data.get('filter_config', {})
    mine_emails = data.get('mine_emails', False)

    # Try multiple possible file locations
    results_file = f"data/results/results_{task_id}.csv"
    if not os.path.exists(results_file):
        # Maybe it was already processed once? Check processed folder or task result
        task = task_manager.get_task_as_dict(task_id)
        if task and task.get('result') and task['result'].get('results_file'):
            results_file = task['result']['results_file']
        else:
            return jsonify({"success": False, "error": "Results file not found"}), 404

    proc_task_id = task_manager.create_task('Processing Results')

    task_manager.run_in_background(
        run_full_pipeline,
        proc_task_id, results_file,
        filter_config, mine_emails
    )

    return jsonify({"success": True, "task_id": proc_task_id})
