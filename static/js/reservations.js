const form = document.getElementById('resForm');
const availBadge = document.getElementById('availBadge');
const myResBody = document.getElementById('myResBody');

// -------- Client-side validation (dual-layer) --------
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  form.classList.add('was-validated');

  const fid = document.getElementById('facility').value;
  const start = document.getElementById('start').value;
  const end = document.getElementById('end').value;


  if (!fid || !start || !end) return;
  if (new Date(end) <= new Date(start)) {
    showBadge('End must be after start', 'danger');
    return;
  }

  // 1. Check availability via fetch
  const params = new URLSearchParams({ facility_id: fid, start, end });
  const avail = await fetch(`/api/check-availability/?${params}`).then(r => r.json());

  if (!avail.available) {
    showBadge('Slot conflicts with existing booking', 'danger');
    return;
  }

  // 2. Submit reservation (CSRF)
  const res = await fetch('/api/reservations/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': window.CSRF_TOKEN,
    },
    body: JSON.stringify({ facility_id: fid, start, end }),
  });

  const data = await res.json();
  if (res.ok) {
    showBadge(`✔ Submitted (#${data.id})`, 'success');
    form.reset(); form.classList.remove('was-validated');
    loadMyReservations();
  } else {
    showBadge(data.error || 'Submission failed', 'danger');
  }
});

function showBadge(msg, variant) {
  availBadge.className = `badge bg-${variant}`;
  availBadge.textContent = msg;
}

// -------- Async table refresh --------
async function loadMyReservations() {
  const res = await fetch('/api/reservations/mine/').then(r => r.json());
  myResBody.innerHTML = res.reservations.map(r => `
    <tr>
      <td>${escapeHtml(r.facility)}</td>
      <td>${new Date(r.start).toLocaleString()}</td>
      <td>${new Date(r.end).toLocaleString()}</td>
      <td><span class="badge bg-${statusColor(r.status)}">${escapeHtml(r.status)}</span></td>
    </tr>
  `).join('');
}

function statusColor(s) {
  return { pending: 'warning', approved: 'success', rejected: 'danger', completed: 'secondary' }[s] || 'secondary';
}

// XSS prevention for dynamic DOM injection
function escapeHtml(str) {
  const d = document.createElement('div');
  d.textContent = str;
  return d.innerHTML;
}

loadMyReservations();

document.addEventListener('notify:reservation.updated', () => loadMyReservations());
document.addEventListener('notify:reservation.created', () => loadMyReservations());