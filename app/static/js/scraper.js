// Scraper.js
let currentTaskId = null;
let eventSource = null;

// ─────────────────────────────────────────────────────
// START SCRAPING
// ─────────────────────────────────────────────────────
document.getElementById('startBtn').addEventListener('click', async () => {

    const queries = document.getElementById('queries').value
        .split('\n').map(q => q.trim()).filter(Boolean);
    const location = document.getElementById('location').value.trim();
    const maxResults = parseInt(document.getElementById('maxResults').value);
    const headless = document.getElementById('headlessMode').checked;

    // Validate
    if (queries.length === 0) {
        toastr.error('Enter at least one search query');
        return;
    }
    if (!location) {
        toastr.error('Enter a target location');
        return;
    }

    // Update UI
    document.getElementById('startBtn').classList.add('d-none');
    document.getElementById('stopBtn').classList.remove('d-none');
    setStatusBadge('running', '🔄 RUNNING');
    appendLog('Starting scraper request...');

    try {
        const response = await fetch('/api/scraper/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                queries,
                location,
                max_results: maxResults,
                headless
            })
        });
        const data = await response.json();

        if (!data.success) {
            toastr.error(data.error);
            resetButtons();
            return;
        }

        currentTaskId = data.task_id;
        toastr.info(`Scraping ${queries.length} queries...`);
        startProgressStream(currentTaskId);
    } catch (err) {
        toastr.error('Network error. Failed to start scraper.');
        resetButtons();
    }
});

// ─────────────────────────────────────────────────────
// SSE STREAM
// ─────────────────────────────────────────────────────
function startProgressStream(taskId) {
    if (eventSource) eventSource.close();
    eventSource = new EventSource(`/api/scraper/stream/${taskId}`);

    eventSource.onmessage = (event) => {
        const task = JSON.parse(event.data);
        updateProgressUI(task);

        if (task.status === 'completed') {
            setStatusBadge('success', '✅ COMPLETE');
            eventSource.close();
            onScrapingComplete(task.result);
        }
        else if (task.status === 'failed') {
            setStatusBadge('danger', '❌ FAILED');
            eventSource.close();
            toastr.error(task.error || 'Scraping failed');
            resetButtons();
        }
    };

    eventSource.onerror = (err) => {
        console.error("SSE error, falling back to polling", err);
        eventSource.close();
        startPolling(taskId);
    };
}

function updateProgressUI(task) {
    document.getElementById('progressBar').style.width = task.progress + '%';
    document.getElementById('progressText').innerText = task.progress + '%';
    document.getElementById('currentMessage').innerHTML = `<i class="bi bi-info-circle me-2"></i>${task.message}`;
    document.getElementById('taskName').innerText = `Current Task: ${task.name}`;

    // Last log line
    if (task.logs && task.logs.length > 0) {
        const lastLog = task.logs[task.logs.length - 1];
        appendLog(lastLog, true);
    }
}

function startPolling(taskId) {
    const interval = setInterval(async () => {
        try {
            const res = await fetch(`/api/scraper/status/${taskId}`);
            const task = await res.json();
            updateProgressUI(task);
            if (['completed', 'failed'].includes(task.status)) {
                clearInterval(interval);
                if (task.status === 'completed') {
                    setStatusBadge('success', '✅ COMPLETE');
                    onScrapingComplete(task.result);
                } else {
                    setStatusBadge('danger', '❌ FAILED');
                    resetButtons();
                }
            }
        } catch (e) {
            clearInterval(interval);
        }
    }, 2000);
}

// ─────────────────────────────────────────────────────
// UI HELPERS
// ─────────────────────────────────────────────────────
function onScrapingComplete(result) {
    document.getElementById('foundCount').innerText = result?.count || 0;
    document.getElementById('completionPanel').classList.remove('d-none');
    document.getElementById('completionPanel').classList.add('animate__fadeInUp');
    document.getElementById('stopBtn').classList.add('d-none');
    document.getElementById('processBtn').classList.remove('d-none');
    toastr.success(`Found ${result?.count} businesses! Ready for processing.`);
}

function resetButtons() {
    document.getElementById('startBtn').classList.remove('d-none');
    document.getElementById('stopBtn').classList.add('d-none');
    document.getElementById('processBtn').classList.add('d-none');
}

function appendLog(message, skipTimestamp = false) {
    const log = document.getElementById('logContainer');
    const time = new Date().toLocaleTimeString();
    const line = document.createElement('div');
    line.className = 'mb-1';
    line.innerText = skipTimestamp ? message : `[${time}] ${message}`;

    // Simple check to avoid double logging the same exact line from status updates
    if (log.lastChild && log.lastChild.innerText === line.innerText) return;

    log.appendChild(line);
    log.scrollTop = log.scrollHeight;
}

function setStatusBadge(type, text) {
    const badge = document.getElementById('statusBadge');
    badge.className = `badge bg-${type}`;
    badge.innerText = text;
}

// ─────────────────────────────────────────────────────
// PROCESS RESULTS
// ─────────────────────────────────────────────────────
document.getElementById('processBtn').addEventListener('click', async () => {
    const filterConfig = {
        min_rating: parseFloat(document.getElementById('filterRating').value) || 0,
        require_website: document.getElementById('filterWebsite').checked,
        keywords_include: document.getElementById('keywordsInclude').value
            .split(',').map(k => k.trim()).filter(Boolean),
    };

    const mineEmails = document.getElementById('mineEmails').checked;

    setStatusBadge('primary', '⚙️ PROCESSING');
    appendLog('Starting pipeline processing (Deduplication -> Filter -> Mining)...');

    try {
        const response = await fetch(`/api/scraper/process/${currentTaskId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filter_config: filterConfig, mine_emails: mineEmails })
        });
        const data = await response.json();

        if (data.success) {
            toastr.success('Pipeline started in background');
            startProgressStream(data.task_id);
            // Re-hide the process panel or button while it runs
            document.getElementById('processBtn').classList.add('disabled');
        } else {
            toastr.error(data.error);
        }
    } catch (err) {
        toastr.error('Failed to start processing pipeline.');
    }
});

// Presets
document.getElementById('presetTech').onclick = () => {
    document.getElementById('queries').value = 'software house\nIT company\nweb development agency\nmobile app development\npython development';
};
document.getElementById('presetAI').onclick = () => {
    document.getElementById('queries').value = 'artificial intelligence\nmachine learning company\nAI solutions\ndata science firm';
};
document.getElementById('presetGeneral').onclick = () => {
    document.getElementById('queries').value = 'digital marketing\ngraphic design studio\naccounting firm\nlaw firm';
};
