(function () {
  const TOKEN_KEY = "foodheaven_token";
  const USER_KEY = "foodheaven_user";
  const CART_KEY = "foodHeaven_cart";

  function getApiBase() {
    return (window.FOODHEAVEN_API_URL || "http://localhost:8081").replace(/\/+$/, "");
  }

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
  }

  function setAuth(token, user) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearAuth() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function getUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch {
      return null;
    }
  }

  async function apiRequest(path, options = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    let cleanPath = path;
    if (cleanPath.startsWith("/api/")) {
      const [base, query] = cleanPath.split("?");
      cleanPath = (base.endsWith("/") ? base : `${base}/`) + (query ? `?${query}` : "");
    }

    const res = await fetch(`${getApiBase()}${cleanPath}`, {
      method: options.method || "GET",
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || `Request failed (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  // ── Cart Helpers ────────────────────────────────────────────────────────────

  function getCart() {
    try {
      return JSON.parse(localStorage.getItem(CART_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveCart(cart) {
    localStorage.setItem(CART_KEY, JSON.stringify(cart));
    updateCartBadge();
  }

  function addToCart(item) {
    const cart = getCart();
    const existing = cart.find((i) => i.id === item.id);
    if (existing) {
      existing.quantity += 1;
    } else {
      cart.push(Object.assign({}, item, { quantity: 1 }));
    }
    saveCart(cart);
  }

  function removeFromCart(itemId) {
    const cart = getCart().filter((i) => i.id !== itemId);
    saveCart(cart);
  }

  function updateQuantity(itemId, qty) {
    const cart = getCart();
    const item = cart.find((i) => i.id === itemId);
    if (item) {
      item.quantity = Math.max(1, qty);
      saveCart(cart);
    }
  }

  function clearCart() {
    localStorage.removeItem(CART_KEY);
    updateCartBadge();
  }

  function updateCartBadge() {
    const cart = getCart();
    const count = cart.reduce((sum, i) => sum + (i.quantity || 1), 0);
    const badges = document.querySelectorAll(".cart-count-badge");
    badges.forEach((b) => {
      b.textContent = count;
      b.style.display = count > 0 ? "inline-flex" : "none";
    });
  }

  // Navbar rendering helper
  function initNavbar(activePage) {
    const user = getUser();
    const authContainer = document.getElementById("nav-auth-links");
    if (authContainer) {
      if (user) {
        authContainer.innerHTML = `
          <div class="flex items-center gap-3">
            <span class="text-xs font-semibold text-amber-400">Hi, ${user.username}</span>
            ${user.is_staff ? `<a href="/admin/dashboard.html" class="text-xs bg-amber-500/20 text-amber-400 px-3 py-1 rounded-full border border-amber-500/30">Admin</a>` : ""}
            <button id="logout-btn" class="text-xs text-stone-400 hover:text-rose-400 transition-colors">Logout</button>
          </div>
        `;
        document.getElementById("logout-btn")?.addEventListener("click", () => {
          clearAuth();
          window.location.reload();
        });
      } else {
        authContainer.innerHTML = `
          <a href="/login.html" class="text-xs text-stone-300 hover:text-amber-400 uppercase tracking-widest font-semibold transition-colors">Login</a>
          <a href="/register.html" class="bg-amber-500 text-stone-950 px-4 py-1.5 rounded-full text-xs font-bold uppercase tracking-widest hover:bg-amber-400 transition-all">Sign Up</a>
        `;
      }
    }
    updateCartBadge();
  }

  window.FoodHeaven = {
    apiRequest,
    setAuth,
    clearAuth,
    getUser,
    getToken,
    getCart,
    saveCart,
    addToCart,
    removeFromCart,
    updateQuantity,
    clearCart,
    updateCartBadge,
    initNavbar,
  };

  document.addEventListener("DOMContentLoaded", () => {
    updateCartBadge();
  });
})();
