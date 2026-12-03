console.log("dashboard.js loaded!");

// ---- INITIALIZE ----
document.addEventListener('DOMContentLoaded', () => {
    drawChart();
    loadPending();
});

// ---- CHART ----
async function drawChart() {
  try {
    const res = await fetch('/api/admin/metrics/');
    const data = await res.json();
    const canvas = document.getElementById('utilChart');
    
    if (canvas) {
      new Chart(canvas, {
        type: 'bar',
        data: {
          labels: data.labels,
          datasets: [{
            label: 'Approved Reservations',
            data: data.data,
            backgroundColor: 'rgba(13,110,253,0.6)',
            borderColor: 'rgb(13,110,253)',
            borderWidth: 1,
          }],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
      console.log("Chart drawn successfully.");
    }
  } catch (err) {
    console.error('Chart failed:', err);
  }
}

// ---- PENDING TABLE ----
async function loadPending() {
  try {
    const res = await fetch('/api/admin/pending/');
    const data = await res.json();
    const tbody = document.getElementById('pendingBody');

    if (!tbody) {
        console.error("Could not find element with id 'pendingBody'");
        return;
    }
    
    tbody.innerHTML = ""; // clear loading state

    if (!data.reservations || data.reservations.length === 0) {
      tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-4">No pending reservations</td></tr>`;
      return;
    }

    let html = "";
    data.reservations.forEach(r => {
        html += `
          <tr>
            <td>${escapeHtml(r.user)}</td>
            <td>${escapeHtml(r.facility)}</td>
            <td>${new Date(r.start).toLocaleString()}</td>
            <td><button class="btn btn-sm btn-primary" onclick="openModal(${r.id}, '${escapeHtml(r.user)}', '${escapeHtml(r.facility)}', '${r.start}')">Review</button></td>
          </tr>
        `;
    });
    tbody.innerHTML = html;
    console.log("Pending table populated.");
  } catch (err) {
    console.error('Pending list failed:', err);
  }
}

// ---- MODAL & ACTIONS ----
function openModal(id, user, facility, start) {
  window.currentResId = id;
  const body = document.getElementById('decideBody');
  if (body) {
      body.innerHTML = `<p><b>${user}</b> requests <b>${facility}</b></p><p>${new Date(start).toLocaleString()}</p>`;
  }
  new bootstrap.Modal(document.getElementById('decideModal')).show();
}

async function decide(decision) {
  await fetch(`/api/admin/reservations/${window.currentResId}/decide/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': window.CSRF_TOKEN },
    body: JSON.stringify({ decision }),
  });
  bootstrap.Modal.getInstance(document.getElementById('decideModal')).hide();
  loadPending();
  drawChart();
}

function escapeHtml(s) { 
    const d = document.createElement('div'); 
    d.textContent = s; 
    return d.innerHTML; 
}