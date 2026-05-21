// YONIK KITCHEN – Main JS

document.addEventListener('DOMContentLoaded', function () {

  // ── Cart badge count ──
  function updateCartBadge() {
    const badge = document.getElementById('cartBadge');
    if (!badge) return;
    fetch('/api/cart_count')
      .then(r => r.json())
      .then(data => {
        badge.textContent = data.count || 0;
        badge.style.display = data.count > 0 ? 'flex' : 'none';
      })
      .catch(() => {});
  }
  updateCartBadge();

  // ── Auto-dismiss alerts after 4s ──
  document.querySelectorAll('.alert').forEach(function (el) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
      bsAlert.close();
    }, 4000);
  });

  // ── Confirm delete buttons ──
  document.querySelectorAll('[data-confirm]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      if (!confirm(btn.dataset.confirm)) e.preventDefault();
    });
  });

  // ── Add-to-cart animation ──
  document.querySelectorAll('.btn-accent').forEach(function (btn) {
    if (btn.closest('form') && btn.textContent.includes('Add to Cart')) {
      btn.addEventListener('click', function () {
        btn.innerHTML = '<i class="bi bi-check2"></i> Added!';
        setTimeout(() => {
          btn.innerHTML = '<i class="bi bi-cart-plus me-1"></i>Add to Cart';
        }, 1200);
      });
    }
  });

  // ── Active nav link highlight ──
  const currentPath = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(function (link) {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
    }
  });

});
