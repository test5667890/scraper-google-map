// Outreach.js
let currentTaskId = null;
let eventSource = null;
let resumePath = null;

// ─────────────────────────────────────────────────────
// SMTP TEST
// ─────────────────────────────────────────────────────
document.getElementById('testSmtp').addEventListener('click', async () => {
    const config = collectSenderConfig();
    if (!config.sender_email || !config.smtp_password) {
        toastr.warning('Please enter sender email and app password');
        return;
    }

    toastr.info('Testing SMTP connection...');
    try {
        const res = await fetch('/api/email/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        const data = await res.json();
        if (data.success) {
            toastr.success('✅ SMTP connected! Test email sent.');
        } else {
            toastr.error(`❌ ${data.error}`);
        }
    } catch (err) {
        toastr.error('Network error. Failed to test SMTP.');
    }
});

// ─────────────────────────────────────────────────────
// RESUME UPLOAD
// ─────────────────────────────────────────────────────
document.getElementById('resumeUpload').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('resume', file);

    try {
        toastr.info('Uploading resume...');
        const res = await fetch('/api/email/upload-resume', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data.success) {
            resumePath = data.resume_path;
            const statusEl = document.getElementById('resumeStatus');
            statusEl.innerText = `✅ File uploaded: ${file.name}`;
            statusEl.classList.remove('d-none');
            toastr.success('Resume uploaded!');
        } else {
            toastr.error(data.error);
        }
    } catch (err) {
        toastr.error('Network error during upload');
    }
});

// ─────────────────────────────────────────────────────
// EMAIL PREVIEW
// ─────────────────────────────────────────────────────
document.getElementById('previewBtn').addEventListener('click', async () => {
    const senderName = document.getElementById('senderName').value;
    const emailBody = document.getElementById('emailBody').value;

    const params = new URLSearchParams({
        company_name: 'TechSoft Karachi',
        position: 'Junior Python Developer',
        sender_name: senderName || 'Ali',
        template: emailBody
    });

    try {
        const res = await fetch(`/api/email/preview?${params}`);
        const data = await res.json();

        const previewEl = document.getElementById('emailPreview');
        const panelEl = document.getElementById('previewPanel');

        previewEl.innerText = data.preview;
        panelEl.classList.remove('d-none');
        panelEl.classList.add('animate__fadeIn');
        toastr.info('Preview generated!');
    } catch (err) {
        toastr.error('Failed to generate preview');
    }
});

// ─────────────────────────────────────────────────────
// START CAMPAIGN
// ─────────────────────────────────────────────────────
document.getElementById('sendBtn').addEventListener('click', async () => {
    const positions = [...document.querySelectorAll('.position-check:checked')]
        .map(cb => cb.value);

    if (positions.length === 0) {
        toastr.error('Select at least one target position');
        return;
    }

    const config = collectSenderConfig();
    if (!config.sender_email || !config.smtp_password) {
        toastr.error('Email and SMTP password are required');
        return;
    }

    const payload = {
        ...config,
        resume_path: resumePath,
        subject_template: document.getElementById('emailSubject').value,
        email_template: document.getElementById('emailBody').value,
        positions,
        delay_seconds: parseInt(document.getElementById('delaySeconds').value) || 30,
        file_id: '' // Use latest processed file by default
    };

    try {
        const res = await fetch('/api/email/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!data.success) {
            toastr.error(data.error);
            return;
        }

        toastr.success(`Campaign started for ${data.total_emails} leads!`);
        document.getElementById('sendBtn').classList.add('d-none');
        document.getElementById('stopSendBtn').classList.remove('d-none');
        document.getElementById('sendStatus').innerText = 'RUNNING';
        document.getElementById('sendStatus').className = 'badge bg-primary';
        document.getElementById('remainingCount').innerText = data.total_emails;

        startSendStream(data.task_id);
    } catch (err) {
        toastr.error('Failed to start campaign');
    }
});

// ─────────────────────────────────────────────────────
// STREAM PROGRESS
// ─────────────────────────────────────────────────────
function startSendStream(taskId) {
    if (eventSource) eventSource.close();
    eventSource = new EventSource(`/api/scraper/stream/${taskId}`);

    eventSource.onmessage = (event) => {
        const task = JSON.parse(event.data);

        document.getElementById('sendProgressBar').style.width = task.progress + '%';
        document.getElementById('sendProgressText').innerText = task.progress + '%';

        if (task.logs && task.logs.length > 0) {
            const lastLog = task.logs[task.logs.length - 1];
            appendSendLog(lastLog);
        }

        if (task.result) {
            document.getElementById('sentCount').innerText = task.result.sent || 0;
            document.getElementById('failedCount').innerText = task.result.failed || 0;
            const remaining = (task.result.total - (task.result.sent || 0) - (task.result.failed || 0) - (task.result.skipped || 0));
            document.getElementById('remainingCount').innerText = Math.max(0, remaining);
        }

        if (['completed', 'failed'].includes(task.status)) {
            eventSource.close();
            document.getElementById('sendStatus').innerText = task.status.toUpperCase();
            document.getElementById('sendStatus').className = `badge bg-${task.status === 'completed' ? 'success' : 'danger'}`;
            document.getElementById('sendBtn').classList.remove('d-none');
            document.getElementById('stopSendBtn').classList.add('d-none');
            if (task.status === 'completed') toastr.success('Campaign finished!');
        }
    };
}

function appendSendLog(message) {
    const log = document.getElementById('sendLog');
    const time = new Date().toLocaleTimeString();
    const line = document.createElement('div');
    line.className = 'mb-1 small';
    line.innerText = message.startsWith('[') ? message : `[${time}] ${message}`;

    // Check for duplicate logs
    if (log.lastChild && log.lastChild.innerText === line.innerText) return;

    log.appendChild(line);
    log.scrollTop = log.scrollHeight;
}

function collectSenderConfig() {
    return {
        sender_name: document.getElementById('senderName').value,
        sender_email: document.getElementById('senderEmail').value,
        smtp_password: document.getElementById('smtpPassword').value,
        smtp_host: 'smtp.gmail.com',
        smtp_port: 587
    };
}
