const $ = (id) => document.getElementById(id);
const esc = (value) => String(value).replace(/[&<>"']/g, (char) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const number = (value) => new Intl.NumberFormat().format(value);
const bytes = (value) => {
  if (value < 1024) return `${value} B`;
  const units = ['KB', 'MB', 'GB', 'TB'];
  let i = -1;
  do { value /= 1024; i++; } while (value >= 1024 && i < units.length - 1);
  return `${value.toFixed(1)} ${units[i]}`;
};
const empty = (message) => `<p class="empty">${esc(message)}</p>`;
let report;

function render() {
  $('repo-name').textContent = report.name;
  $('crumb-name').textContent = report.name;
  $('branch').textContent = `⌁ ${report.branch}`;
  $('path').textContent = report.root;
  $('commit-count').textContent = number(report.analyzed_commits);
  $('contributor-count').textContent = number(report.contributors.length);
  $('file-count').textContent = number(report.file_count);
  $('repo-size').textContent = bytes(report.total_bytes);
  $('generated').textContent = report.generated_on;

  const activity = report.activity.slice(-12);
  const maxActivity = Math.max(1, ...activity.map((item) => item.commits));
  $('activity-chart').innerHTML = activity.length ? activity.map((item) => `
    <div class="bar-column" title="${esc(item.month)}: ${item.commits} commits">
      <span class="bar-value">${item.commits || ''}</span>
      <div class="bar-track"><div class="bar" style="height:${Math.max(3, item.commits / maxActivity * 100)}%"></div></div>
      <span class="bar-label">${esc(item.month.slice(5))}</span>
    </div>`).join('') : empty('No commits yet.');

  const maxContributor = Math.max(1, ...report.contributors.map((item) => item.commits));
  $('contributors').innerHTML = report.contributors.slice(0, 7).map((item, index) => `
    <div class="rank-row"><span class="rank">${String(index + 1).padStart(2, '0')}</span><span class="avatar">${esc(item.name.slice(0, 1).toUpperCase())}</span><div class="rank-main"><strong>${esc(item.name)}</strong><div class="mini-track"><div style="width:${item.commits / maxContributor * 100}%"></div></div></div><span class="rank-value">${number(item.commits)}</span></div>`).join('') || empty('No contributors yet.');

  const maxChurn = Math.max(1, ...report.hotspots.map((item) => item.churn));
  $('hotspot-list').innerHTML = report.hotspots.slice(0, 6).map((item, index) => `
    <div class="detail-row"><span class="rank">${String(index + 1).padStart(2, '0')}</span><div class="detail-main"><strong title="${esc(item.path)}">${esc(item.path)}</strong><div class="mini-track"><div class="coral-fill" style="width:${item.churn / maxChurn * 100}%"></div></div></div><span class="detail-value">${number(item.churn)}</span></div>`).join('') || empty('No line changes in the selected history.');

  const maxBytes = Math.max(1, ...report.extensions.map((item) => item.bytes));
  $('extensions').innerHTML = report.extensions.slice(0, 6).map((item) => `
    <div class="detail-row"><span class="file-type">${esc(item.name)}</span><div class="detail-main"><strong>${number(item.count)} ${item.count === 1 ? 'file' : 'files'}</strong><div class="mini-track"><div class="blue-fill" style="width:${item.bytes / maxBytes * 100}%"></div></div></div><span class="detail-value">${bytes(item.bytes)}</span></div>`).join('') || empty('No tracked files.');

  $('commits').innerHTML = report.recent_commits.map((item) => `
    <div class="commit-row"><span class="commit-node"></span><div><strong title="${esc(item.subject)}">${esc(item.subject)}</strong><small>${esc(item.author)} · ${esc(item.date)} · <code>${esc(item.sha.slice(0, 7))}</code></small></div></div>`).join('') || empty('No commits yet.');

  $('extension-filter').innerHTML = '<option value="">All types</option>' + report.extensions.map((item) => `<option value="${esc(item.name)}">${esc(item.name)}</option>`).join('');
  renderFiles();
}

function renderFiles() {
  const term = $('file-search').value.toLowerCase().trim();
  const ext = $('extension-filter').value;
  const matched = report.files.filter((item) => item.path.toLowerCase().includes(term) && (!ext || item.extension === ext));
  $('file-list').innerHTML = matched.slice(0, 100).map((item) => `<div class="file-row"><span class="file-icon">▤</span><span title="${esc(item.path)}">${esc(item.path)}</span><small>${bytes(item.bytes)}</small></div>`).join('') || empty('No matching files.');
  $('file-summary').textContent = `Showing ${Math.min(matched.length, 100)} of ${number(matched.length)} matching files`;
}

$('file-search').addEventListener('input', () => report && renderFiles());
$('extension-filter').addEventListener('change', () => report && renderFiles());
$('export').addEventListener('click', () => {
  if (!report) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {type: 'application/json'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = `${report.name}-repoatlas.json`;
  link.click();
  URL.revokeObjectURL(url);
});

fetch('/api/report').then((response) => {
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}).then((data) => { report = data; render(); }).catch((error) => {
  $('repo-name').textContent = 'Unable to load repository';
  $('activity-chart').innerHTML = empty(error.message);
});
