(function () {
  // Renders a Bootstrap toast stack + wires an EventSource
  const container = document.createElement('div');
  container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
  container.style.zIndex = '1090';
  document.body.appendChild(container);

  function toast(msg, variant = 'primary') {
    const el = document.createElement('div');
    el.className = `toast align-items-center text-bg-${variant} border-0`;
    el.setAttribute('role', 'alert');
    el.innerHTML = `
      <div class="d-flex">
        <div class="toast-body"></div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto"
                data-bs-dismiss="toast"></button>
      </div>`;
    el.querySelector('.toast-body').textContent = msg; // XSS-safe
    container.appendChild(el);
    const t = new bootstrap.Toast(el, { delay: 6000 });
    t.show();
    el.addEventListener('hidden.bs.toast', () => el.remove());
  }

  function connect() {
    const es = new EventSource('/api/notify/stream/');

    es.addEventListener('connected', () => {
      console.debug('[SSE] connected');
    });

    const handler = (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.message) toast(data.message, severityFor(data.event));
        // let other modules subscribe
        document.dispatchEvent(new CustomEvent('notify:' + data.event, { detail: data }));
      } catch (_) { /* ignore malformed */ }
    };

    ['reservation.created', 'reservation.updated', 'inventory.low', 'message']
      .forEach(evt => es.addEventListener(evt, handler));

    es.onerror = () => {
      // EventSource auto-reconnects, but if it closed permanently, restart after delay
      if (es.readyState === EventSource.CLOSED) {
        setTimeout(connect, 5000);
      }
    };
  }

  function severityFor(evt) {
    if (evt === 'reservation.updated') return 'success';
    if (evt === 'inventory.low')       return 'warning';
    if (evt === 'reservation.created') return 'primary';
    return 'secondary';
  }

  if (window.EventSource) connect();
})();