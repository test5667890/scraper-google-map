// Results.js
let currentPage = 1;
let totalPages = 1;

// ─────────────────────────────────────────────────────
// LOAD RESULTS TABLE
// ─────────────────────────────────────────────────────
async function loadResults() {

    const params = new URLSearchParams({
        page: currentPage,
        per_page: 50,
        search: document.getElementById('searchInput').value.trim(),
        category: document.getElementById('categoryFilter').value,
        has_email: document.getElementById('emailFilter').value,
        file_id: document.getElementById('sessionFilter').value === 'latest' ? '' : document.getElementById('sessionFilter').value
    });

    const response = await fetch(`/api/results/data?${params}`);
    const data = await response.json();

    document.getElementById('totalCount').innerText = data.total;
    totalPages = data.total_pages;

    const tbody = document.getElementById('tableBody');
    tbody.innerHTML = '';

    if (!data.data || data.data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center py-5 text-muted">No records found. Try adjusting filters or starting a new scrape.</td></tr>';
        document.getElementById('emailCount').innerText = '0';
    } else {
        let emailCount = 0;
        data.data.forEach((b, i) => {
            if (b.email) emailCount++;
            const row = buildTableRow(b, (currentPage - 1) * 50 + i + 1);
            tbody.appendChild(row);
        });
        document.getElementById('emailCount').innerText = emailCount;
    }

    updatePaginationUI();
}

function buildTableRow(b, index) {
    const tr = document.createElement('tr');
    tr.style.cursor = 'pointer';
    tr.className = 'border-secondary';
    tr.onclick = () => showBusinessDetail(b);

    const emailCell = b.email
        ? `<span class="badge bg-success-subtle text-success small border border-success-subtle"><i class="bi bi-envelope-check me-1"></i>${b.email}</span>`
        : `<span class="text-muted small">—</span>`;

    const ratingCell = b.rating > 0
        ? `<span class="text-warning small fw-bold">⭐ ${b.rating}</span> <small class="text-muted">(${b.reviews_count})</small>`
        : `<span class="text-muted small">—</span>`;

    const websiteCell = b.website
        ? `<a href="${b.website}" target="_blank" class="btn btn-sm btn-outline-info py-0 px-2 small" onclick="event.stopPropagation()">Visit <i class="bi bi-box-arrow-up-right ms-1"></i></a>`
        : `<span class="text-muted small">—</span>`;

    tr.innerHTML = `
        <td class="ps-3 text-muted small">${index}</td>
        <td class="fw-bold text-light">${b.business_name || '—'}</td>
        <td><span class="badge bg-secondary-subtle text-light border border-secondary">${b.category || '—'}</span></td>
        <td>${ratingCell}</td>
        <td class="small text-muted">${b.phone || '—'}</td>
        <td>${websiteCell}</td>
        <td>${emailCell}</td>
        <td class="pe-3 text-end">
            <button class="btn btn-sm btn-outline-light py-0 border-0 text-muted hover-light" onclick="event.stopPropagation(); showBusinessDetail(${JSON.stringify(b).replace(/"/g, '&quot;')})">
                <i class="bi bi-eye"></i>
            </button>
        </td>`;

    return tr;
}

function updatePaginationUI() {
    document.getElementById('currentPageDisplay').innerText = `Page ${currentPage} of ${totalPages || 1}`;
    document.getElementById('prevPage').classList.toggle('disabled', currentPage <= 1);
    document.getElementById('nextPage').classList.toggle('disabled', currentPage >= totalPages);

    const countOnPage = document.querySelectorAll('#tableBody tr').length;
    const totalCount = parseInt(document.getElementById('totalCount').innerText);
    const start = totalCount > 0 ? (currentPage - 1) * 50 + 1 : 0;
    const end = Math.min(currentPage * 50, totalCount);
    document.getElementById('paginationInfo').innerText = `Showing ${start} to ${end} of ${totalCount} leads`;
}

function showBusinessDetail(b) {
    document.getElementById('modalName').innerText = b.business_name || '—';
    document.getElementById('modalCategory').innerText = b.category || '—';
    document.getElementById('modalAddress').innerText = b.address || '—';
    document.getElementById('modalPhone').innerText = b.phone || '—';
    document.getElementById('modalPhone').href = b.phone ? `tel:${b.phone}` : '#';
    document.getElementById('modalRating').innerHTML = b.rating > 0
        ? `⭐ ${b.rating} <small class="text-muted ms-1">(${b.reviews_count} reviews)</small>` : 'No rating';

    const webEl = document.getElementById('modalWebsite');
    webEl.href = b.website || '#';
    webEl.innerText = b.website || '—';
    webEl.classList.toggle('d-none', !b.website);

    const emailEl = document.getElementById('modalEmail');
    emailEl.href = b.email ? `mailto:${b.email}` : '#';
    emailEl.innerText = b.email || '—';

    document.getElementById('modalEmailBtn').href = b.email ? `mailto:${b.email}` : '#';
    document.getElementById('modalEmailBtn').classList.toggle('disabled', !b.email);

    document.getElementById('modalMapsLink').href = b.google_maps_url || '#';

    new bootstrap.Modal(document.getElementById('detailModal')).show();
}

// ─────────────────────────────────────────────────────
// EVENT HANDLERS
// ─────────────────────────────────────────────────────
document.getElementById('applyFilters').onclick = () => {
    currentPage = 1;
    loadResults();
};

document.getElementById('resetFilters').onclick = () => {
    document.getElementById('searchInput').value = '';
    document.getElementById('categoryFilter').value = 'all';
    document.getElementById('emailFilter').value = 'all';
    document.getElementById('sessionFilter').value = 'latest';
    currentPage = 1;
    loadResults();
};

document.getElementById('prevPage').onclick = (e) => {
    e.preventDefault();
    if (currentPage > 1) {
        currentPage--;
        loadResults();
    }
};

document.getElementById('nextPage').onclick = (e) => {
    e.preventDefault();
    if (currentPage < totalPages) {
        currentPage++;
        loadResults();
    }
};

// ─────────────────────────────────────────────────────
// EXPORTS & UPLOAD
// ─────────────────────────────────────────────────────
document.getElementById('exportCsv').onclick = (e) => {
    e.preventDefault();
    const fileId = document.getElementById('sessionFilter').value === 'latest' ? '' : document.getElementById('sessionFilter').value;
    window.location = `/api/results/export?format=csv&file_id=${fileId}`;
};

document.getElementById('exportExcel').onclick = (e) => {
    e.preventDefault();
    const fileId = document.getElementById('sessionFilter').value === 'latest' ? '' : document.getElementById('sessionFilter').value;
    window.location = `/api/results/export?format=excel&file_id=${fileId}`;
};

document.getElementById('csvUploadInput').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
        toastr.info('Uploading and processing CSV...');
        const response = await fetch('/api/results/upload-csv', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (data.success) {
            toastr.success('CSV uploaded successfully!');
            setTimeout(() => window.location.reload(), 1500);
        } else {
            toastr.error(data.error);
        }
    } catch (err) {
        toastr.error('Network error during upload');
    }
});

// INIT
document.addEventListener('DOMContentLoaded', loadResults);
