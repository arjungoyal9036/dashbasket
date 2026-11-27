async function request(path, options = {}) {
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export const api = {
  health: () => request("/health"),
  products: (category, search) => {
    const query = new URLSearchParams();
    if (category && category !== "All") query.set("category", category);
    if (search.trim()) query.set("search", search.trim());
    return request(`/catalog/products${query.size ? `?${query}` : ""}`);
  },
  cart: (cartId) => request(`/cart/${encodeURIComponent(cartId)}`),
  addItem: (cartId, productId) =>
    request(`/cart/${encodeURIComponent(cartId)}/items`, {
      method: "POST",
      body: JSON.stringify({ product_id: productId, quantity: 1 }),
    }),
  updateItem: (cartId, productId, quantity) =>
    request(`/cart/${encodeURIComponent(cartId)}/items/${productId}`, {
      method: "PATCH",
      body: JSON.stringify({ quantity }),
    }),
  checkout: (cartId, address, paymentMethod) =>
    request("/orders", {
      method: "POST",
      body: JSON.stringify({ cart_id: cartId, address, payment_method: paymentMethod }),
    }),
  chat: (messages) =>
    request("/chat", {
      method: "POST",
      body: JSON.stringify({ messages }),
    }),
};
