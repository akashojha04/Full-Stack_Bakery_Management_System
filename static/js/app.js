const state = { cart: [], page: 1, perPage: 100, loading: false, hasMore: true, allItems: [], authenticated: false };

function e(id) { return document.getElementById(id); }

function applyOfflineStatus() {
  const warning = e('offline-warning');
  if (!navigator.onLine) {
    warning.classList.remove('hidden');
    warning.textContent = 'You are offline. Some functionality may be limited.';
  } else {
    warning.classList.add('hidden');
  }
}

async function updateAuthStatus() {
  const resp = await fetch('/api/auth/me');
  const data = await resp.json();
  const userLabel = e('user-label');
  if (data.authenticated) {
    state.authenticated = true;
    userLabel.textContent = `Hello, ${data.username}`;
    e('btn-login').classList.add('hidden');
    e('btn-logout').classList.remove('hidden');
    e('btn-view-orders').classList.remove('hidden');
    e('btn-checkout').classList.remove('hidden');
  } else {
    state.authenticated = false;
    userLabel.textContent = '';
    e('btn-login').classList.remove('hidden');
    e('btn-logout').classList.add('hidden');
    e('btn-view-orders').classList.add('hidden');
    e('btn-checkout').classList.add('hidden');
  }
}

function renderSkeletons(count = 6) {
  const container = e('items');
  container.innerHTML = Array.from({ length: count }, () =>
    `<article class="menu-item loading-skeleton"></article>`
  ).join('');
}

async function fetchMenu(reset = false) {
  const paramsDebug = {
    category: e('category').value,
    filterCategory: e('filter-category').value,
    minPrice: e('filter-min-price').value,
    maxPrice: e('filter-max-price').value,
    minRating: e('filter-min-rating').value,
    search: e('search').value.trim(),
    sort: e('sort').value
  };
  console.log('fetchMenu starting', paramsDebug);
  if (reset) {
    state.page = 1;
    state.hasMore = true;
    state.allItems = [];
  }

  if (state.loading || !state.hasMore) return;

  state.loading = true;
  applyOfflineStatus();
  e('btn-load-more').classList.add('hidden');
  renderSkeletons(state.perPage);

  const category = e('category').value;
  const q = e('search').value.trim();
  const sortType = e('sort').value;
  const filterCategory = e('filter-category').value;
  const minPrice = e('filter-min-price').value;
  const maxPrice = e('filter-max-price').value;
  const minRating = e('filter-min-rating').value;

  const selectedCategory = filterCategory || category;

  const params = new URLSearchParams({
    page: state.page,
    per_page: state.perPage,
    sort: sortType
  });

  if (selectedCategory) params.append('category', selectedCategory);
  if (q) params.append('q', q);
  if (minPrice) params.append('min_price', minPrice);
  if (maxPrice) params.append('max_price', maxPrice);
  if (minRating) params.append('min_rating', minRating);

  if (!navigator.onLine) {
    const cached = localStorage.getItem('bakery_menu_cache');
    if (cached) {
      const allItems = JSON.parse(cached);
      state.allItems = allItems;
      renderMenu(state.allItems);
      e('btn-load-more').classList.add('hidden');
    } else {
      showMessage('Offline and no cached menu available.', true);
    }
    state.loading = false;
    return;
  }

  try {
    const resp = await fetch('/api/menu?' + params.toString(), { cache: 'no-store' });
    if (!resp.ok) throw new Error('Network response was not ok');

    const data = await resp.json();
    const newItems = data.items || [];

    if (state.page === 1) {
      state.allItems = newItems;
    } else {
      state.allItems = [...state.allItems, ...newItems];
    }

    localStorage.setItem('bakery_menu_cache', JSON.stringify(state.allItems));

    state.hasMore = newItems.length === state.perPage;

    renderMenu(state.allItems);
    renderCategories(data.categories);

    if (state.hasMore) {
      e('btn-load-more').classList.remove('hidden');
    } else {
      e('btn-load-more').classList.add('hidden');
    }

    state.page += 1;
  } catch (error) {
    showMessage('Unable to load menu. Check your internet connection.', true);
    if (state.allItems.length) renderMenu(state.allItems);
  } finally {
    state.loading = false;
    applyOfflineStatus();
  }
}

function renderCategories(categories) {
  const select = e('category');
  const current = select.value;
  select.innerHTML = '<option value="">All categories</option>' + categories.map(c => `<option value="${c}" ${current===c?'selected':''}>${c}</option>`).join('');
}

function getCakeImage(category) {
  const images = {
    'Cakes': 'https://images.unsplash.com/photo-1542831371-d531d36971e6?auto=format&fit=crop&w=800&q=80',
    'Pastries': 'https://images.unsplash.com/photo-1519682337058-a94d519337bc?auto=format&fit=crop&w=800&q=80',
    'Beverages': 'https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=800&q=80',
    'Meals': 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80'
  };
  return images[category] || 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80';
}

function renderMenu(items) {
  console.log('renderMenu items length', items.length);
  const container = e('items');
  if (!items.length) {
    container.innerHTML = '<p>No matching items found. Please adjust your filters.</p>';
    return;
  }

  const iconMap = {
    Cakes: '/static/images/cake.svg',
    Pastries: '/static/images/pastry.svg',
    Beverages: '/static/images/drink.svg',
    Meals: '/static/images/meal.svg'
  };

  container.innerHTML = items.map(item => {
    const categoryIcon = iconMap[item.category] || '/static/images/fallback.svg';
    return `
      <article class="menu-item">
        <div class="menu-item-image">
          <img loading="lazy" src="${item.image || getCakeImage(item.category)}" alt="${item.name}" onerror="this.onerror=null;this.src='${getCakeImage(item.category)}'" />
          <div class="menu-item-badge">
            <img src="${categoryIcon}" alt="${item.category} icon" class="menu-item-badge-icon" />
          </div>
        </div>
        <div class="menu-item-content">
          <div class="menu-item-header">
            <h3>${item.name}</h3>
            <div class="menu-item-rating">
              <span class="stars">${'★'.repeat(Math.floor(item.average_rating))}${'☆'.repeat(5 - Math.floor(item.average_rating))}</span>
              <span class="rating-text">${item.average_rating.toFixed(1)} (${item.review_count})</span>
            </div>
          </div>
          <p class="menu-item-description">${item.description || 'No description available.'}</p>
          <div class="menu-item-footer">
            <div class="menu-item-price">$${item.price.toFixed(2)}</div>
            <div class="menu-item-actions">
              <a href="#" class="text-link review-link" data-id="${item.id}" data-name="${item.name}">Reviews</a>
              <a href="#" class="text-link cart-link" data-id="${item.id}" data-name="${item.name}" data-price="${item.price}">Add to Cart</a>
            </div>
          </div>
        </div>
      </article>
    `;
  }).join('');

  container.querySelectorAll('.text-link').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      if (link.classList.contains('review-link')) {
        openReviewDialog(Number(link.dataset.id), link.dataset.name);
      } else if (link.classList.contains('cart-link')) {
        addToCart({
          id: Number(link.dataset.id),
          name: link.dataset.name,
          price: Number(link.dataset.price),
          quantity: 1
        });
      }
    });
  });
}

function openReviewDialog(itemId, itemName) {
  const dialog = e('review-dialog');
  e('review-item-title').textContent = `Reviews for ${itemName}`;
  e('review-list').innerHTML = '<p>Loading reviews...</p>';
  dialog.showModal();
  e('btn-submit-review').dataset.itemId = itemId;

  fetch(`/api/reviews?menu_item_id=${itemId}`)
    .then(resp => resp.json())
    .then(data => {
      if (!data.reviews.length) {
        e('review-list').innerHTML = '<p>No reviews yet.</p>';
        return;
      }
      e('review-list').innerHTML = data.reviews.map(r => `
        <div class="review-item">
          <h4>${r.username} • ${r.rating}★</h4>
          <p>${r.comment || 'No comment provided.'}</p>
          <small>${new Date(r.created_at).toLocaleString()}</small>
        </div>
      `).join('');
    })
    .catch(() => {
      e('review-list').innerHTML = '<p>Unable to load reviews.</p>';
    });
}

function openAuthDialog(mode) {
  const dialog = e('auth-dialog');
  e('auth-title').textContent = mode === 'signup' ? 'Sign Up' : 'Login';
  e('btn-auth-submit').dataset.mode = mode;
  e('auth-errors').textContent = '';
  dialog.showModal();
}

function addToCart(product) {
  const existing = state.cart.find(item => item.id === product.id);
  if (existing) {
    existing.quantity += 1;
  } else {
    state.cart.push(product);
  }
  renderCart();
}

function renderCart() {
  const container = e('cart-items');

  if (!state.cart.length) {
    container.innerHTML = '<p>Your cart is empty.</p>';
    e('total').textContent = '0.00';
    return;
  }

  container.innerHTML = state.cart.map(item => `
    <div>
      <span>${item.name} ($${item.price.toFixed(2)})</span>
      <span>
      <input type="number" min="1" value="${item.quantity}" data-id="${item.id}" />
      <button data-remove="${item.id}">x</button>
      </span>
    </div>
  `).join('');

  container.querySelectorAll('input[type=number]').forEach(input => {
    input.addEventListener('change', () => {
      const id = Number(input.dataset.id);
      const q = Number(input.value); if (q <= 0) return;
      const item = state.cart.find(x => x.id === id); if (item) item.quantity = q;
      renderCart();
    });
  });

  container.querySelectorAll('button[data-remove]').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = Number(btn.dataset.remove);
      state.cart = state.cart.filter(x => x.id !== id);
      renderCart();
    });
  });

  const total = state.cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  e('total').textContent = total.toFixed(2);
}

function setupEvents() {
  const refreshMenu = () => fetchMenu(true);

  if (e('search')) e('search').addEventListener('input', refreshMenu);
  if (e('category')) e('category').addEventListener('change', refreshMenu);
  if (e('sort')) e('sort').addEventListener('change', refreshMenu);

  ['filter-category', 'filter-min-price', 'filter-max-price', 'filter-min-rating'].forEach(id => {
    const elem = e(id);
    if (elem) {
      elem.addEventListener('change', refreshMenu);
      if (id === 'filter-min-price' || id === 'filter-max-price') {
        elem.addEventListener('input', refreshMenu);
      }
    }
  });

  if (e('clear-filters')) {
    e('clear-filters').addEventListener('click', () => {
      if (e('filter-category')) e('filter-category').value = '';
      if (e('filter-min-price')) e('filter-min-price').value = '';
      if (e('filter-max-price')) e('filter-max-price').value = '';
      if (e('filter-min-rating')) e('filter-min-rating').value = '';
      refreshMenu();
    });
  }

  if (e('btn-filters')) {
    e('btn-filters').addEventListener('click', () => {
      const panel = e('filter-panel');
      if (panel) panel.classList.toggle('hidden');
    });
  }

  if (e('hero-explore')) e('hero-explore').addEventListener('click', () => window.scrollTo({ top: document.querySelector('.menu-panel').offsetTop - 80, behavior: 'smooth' }));
  if (e('btn-load-more')) e('btn-load-more').addEventListener('click', () => fetchMenu());

  if (e('btn-checkout')) {
    e('btn-checkout').addEventListener('click', () => {
      if (!state.cart.length) {
        showMessage('Cart is empty.', true);
        return;
      }
      if (!state.authenticated) {
        showMessage('Please login to place an order.', true);
        return;
      }
      e('checkout-form').classList.toggle('hidden');
    });
  }

  window.addEventListener('online', () => {
    applyOfflineStatus();
    if (!state.allItems.length) fetchMenu(true);
  });
  window.addEventListener('offline', applyOfflineStatus);

  e('btn-login').addEventListener('click', () => {
    window.location.href = '/login';
  });

  e('btn-logout').addEventListener('click', () => {
    fetch('/api/auth/logout', { method:'POST' })
      .then(() => updateAuthStatus());
  });

  // keep compatibility with optional modal auth dialog in case used in the future
  if (e('btn-auth-submit')) {
    e('btn-auth-submit').addEventListener('click', async () => {
      const mode = e('btn-auth-submit').dataset.mode;
      const username = e('auth-username').value.trim();
      const password = e('auth-password').value;

      if (!username || !password) {
        e('auth-errors').textContent = 'Username and password are required.';
        return;
      }

      const endpoint = mode === 'signup' ? '/api/auth/signup' : '/api/auth/login';
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({username, password})
      });

      const data = await resp.json();
      if (!resp.ok) {
        e('auth-errors').textContent = data.error || 'Authentication failed';
        return;
      }

      e('auth-dialog').close();
      updateAuthStatus();
    });
  }

  e('close-review').addEventListener('click', () => e('review-dialog').close());
  e('close-auth').addEventListener('click', () => e('auth-dialog').close());

  e('btn-submit-review').addEventListener('click', async () => {
    const itemId = Number(e('btn-submit-review').dataset.itemId);
    const rating = Number(e('review-rating').value);
    const comment = e('review-comment').value.trim();

    const resp = await fetch('/api/reviews', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({menu_item_id: itemId, rating, comment})
    });

    if (!resp.ok) {
      const err = await resp.json();
      showMessage(err.error || 'Could not post review', true);
      return;
    }
    showMessage('Review posted successfully', false);
    e('review-comment').value = '';
    openReviewDialog(itemId, '');
    fetchMenu(true);
  });

  e('btn-place-order').addEventListener('click', placeOrder);

  e('btn-view-orders').addEventListener('click', async () => {
    const dialog = e('orders-dialog');
    const resp = await fetch('/api/orders');
    if (!resp.ok) {
      showMessage('Unable to load orders. Please login and try again.', true);
      return;
    }
    const data = await resp.json();
    const list = e('orders-list');
    list.innerHTML = data.orders.map(order => `
      <div class="order-card">
        <strong>#${order.id}</strong> ${order.customer_name || 'Guest'} - $${order.total.toFixed(2)} - ${order.status}<br>
        ${new Date(order.created_at).toLocaleString()}<br>
        Items: ${order.items.map(i => `${i.name}x${i.quantity}`).join(', ')}
      </div>
    `).join('');
    dialog.showModal();
  });

  e('close-orders').addEventListener('click', () => e('orders-dialog').close());
}

async function placeOrder() {
  if (!state.authenticated) {
    showMessage('Please login before placing an order.', true);
    return;
  }

  const name = e('name').value.trim();
  const phone = e('phone').value.trim();
  const address = e('address').value.trim();

  if (!state.cart.length) {
    showMessage('Cart is empty.', true);
    return;
  }

  if (!name || !phone || !address) {
    showMessage('Please provide name, phone, and address.', true);
    return;
  }

  const body = {
    customer_name: name,
    customer_phone: phone,
    customer_address: address,
    cart: state.cart
  };

  const resp = await fetch('/api/order', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  });

  if (!resp.ok) {
    const err = await resp.json();
    return showMessage(err.error || 'Failed to place order', true);
  }

  const data = await resp.json();
  showMessage(`Order #${data.order_id} placed, total $${data.total.toFixed(2)}`, false);
  state.cart = [];
  renderCart();
  e('checkout-form').classList.add('hidden');
  e('name').value = e('phone').value = e('address').value = '';
  fetchMenu();
}

function showMessage(msg, isError = false) {
  const el = e('message');
  el.textContent = msg;
  el.style.color = isError ? '#c53030' : '#2f855a';
  setTimeout(() => { el.textContent = ''; }, 5000);
}

window.addEventListener('DOMContentLoaded', () => {
  console.log('Setting up events...');
  setupEvents();
  updateAuthStatus();
  fetchMenu(true);
  renderCart();
});
