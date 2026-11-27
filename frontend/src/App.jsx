import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";

const categories = [
  { name: "All", emoji: "✳" },
  { name: "Fruits", emoji: "🍓" },
  { name: "Vegetables", emoji: "🥦" },
  { name: "Dairy", emoji: "🥛" },
  { name: "Bakery", emoji: "🥐" },
  { name: "Snacks", emoji: "🍿" },
];

const productImages = {
  1: "alphonso-mangoes",
  2: "avocado",
  3: "farm-milk",
  4: "sourdough",
  5: "blueberries",
  6: "spinach",
  7: "free-range-eggs",
  8: "chocolate-cookies",
};

const money = (amount) => `₹${Number(amount).toLocaleString("en-IN")}`;
const imagePath = (name, format = "png") => `/images/${name}.${format}`;
const chatSuggestions = [
  "What fruit do you have?",
  "Suggest a quick breakfast",
  "How does delivery work?",
];

function restoreIllustration(event, name) {
  const image = event.currentTarget;
  if (image.dataset.fallback === "true") {
    image.hidden = true;
    return;
  }
  image.dataset.fallback = "true";
  image.src = imagePath(name, "svg");
}

function createGuestCartId() {
  const browserCrypto = window.crypto;
  if (typeof browserCrypto?.randomUUID === "function") {
    return `guest-${browserCrypto.randomUUID()}`;
  }

  if (typeof browserCrypto?.getRandomValues === "function") {
    const bytes = browserCrypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
    return `guest-${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  return `guest-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

function getCartId() {
  const saved = window.localStorage.getItem("dashbasket-cart-id");
  if (saved) return saved;
  const id = createGuestCartId();
  window.localStorage.setItem("dashbasket-cart-id", id);
  return id;
}

function App() {
  const cartId = useMemo(getCartId, []);
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState({ items: [], item_count: 0, subtotal: 0 });
  const [category, setCategory] = useState("All");
  const [search, setSearch] = useState("");
  const [cartOpen, setCartOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [address, setAddress] = useState("24, Green Park, Bengaluru");
  const [paymentMethod, setPaymentMethod] = useState("upi");
  const [order, setOrder] = useState(null);
  const [notice, setNotice] = useState("");
  const [chatOpen, setChatOpen] = useState(false);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatDraft, setChatDraft] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatError, setChatError] = useState("");
  const chatEndRef = useRef(null);

  const loadProducts = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      setProducts(await api.products(category, search));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, [category, search]);

  const loadCart = useCallback(async () => {
    try {
      setCart(await api.cart(cartId));
    } catch (requestError) {
      setError(requestError.message);
    }
  }, [cartId]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  useEffect(() => {
    loadCart();
  }, [loadCart]);

  useEffect(() => {
    if (chatOpen) chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages, chatBusy, chatOpen]);

  async function addItem(productId) {
    try {
      const nextCart = await api.addItem(cartId, productId);
      setCart(nextCart);
      setNotice("Added to your basket");
      window.setTimeout(() => setNotice(""), 1800);
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function changeQuantity(productId, quantity) {
    try {
      setCart(await api.updateItem(cartId, productId, quantity));
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function placeOrder(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const placedOrder = await api.checkout(cartId, address, paymentMethod);
      setOrder(placedOrder);
      setCart(await api.cart(cartId));
      setCartOpen(false);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function sendChat(event, suggestedMessage) {
    event?.preventDefault();
    const text = (suggestedMessage ?? chatDraft).trim();
    if (!text || chatBusy) return;

    const nextMessages = [...chatMessages, { role: "user", content: text }].slice(-10);
    setChatMessages(nextMessages);
    setChatDraft("");
    setChatBusy(true);
    setChatError("");
    try {
      const { reply } = await api.chat(nextMessages);
      setChatMessages([...nextMessages, { role: "assistant", content: reply }].slice(-10));
    } catch (requestError) {
      setChatError(requestError.message);
    } finally {
      setChatBusy(false);
    }
  }

  function startNewChat() {
    setChatMessages([]);
    setChatError("");
    setChatDraft("");
  }

  const quantities = Object.fromEntries(cart.items.map((item) => [item.id, item.quantity]));
  const deliveryFee = cart.subtotal >= 299 || cart.subtotal === 0 ? 0 : 25;

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="DashBasket home">
          <span className="brand-mark">d</span>
          <span>dash<span className="brand-accent">basket</span></span>
        </a>
        <button className="delivery-location" type="button" onClick={() => setCartOpen(true)}>
          <span className="location-pin">⌖</span>
          <span><small>Delivering to</small><strong>Home · Bengaluru</strong></span>
          <span className="chevron">⌄</span>
        </button>
        <div className="topbar-actions">
          <button className="icon-button account-button" type="button" aria-label="Account">☺</button>
          <button className="basket-button" type="button" onClick={() => setCartOpen(true)}>
            <span className="basket-icon">▱</span><span className="basket-label">My basket</span>
            <span className="basket-count">{cart.item_count}</span>
          </button>
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="open-pill"><span /> YOUR NEIGHBOURHOOD, ON SPEED DIAL</div>
            <h1>Good things,<br />in a <span>dash.</span></h1>
            <p>Your everyday favourites, picked fresh and at your door before the kettle boils.</p>
            <div className="hero-promise">
              <span className="promise-icon">◷</span>
              <span><strong>At your door in 10 minutes</strong><small>Freshness is just around the corner</small></span>
            </div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <img
              className="hero-image"
              src={imagePath("hero-groceries")}
              alt=""
              onError={(event) => restoreIllustration(event, "hero-groceries")}
            />
          </div>
          <div className="hero-bottom">
            <span>Fresh picks. Fair prices. Zero fuss.</span>
            <span className="hero-dots"><i /><i /><i /></span>
          </div>
        </section>

        <section className="shop-section" id="shop">
          <div className="section-heading">
            <div>
              <span className="eyebrow">THE GOOD STUFF</span>
              <h2>Today’s fresh picks <span>✳</span></h2>
              <p>Little joys, delivered in a dash.</p>
            </div>
            <label className="search-box">
              <span>⌕</span>
              <input
                type="search"
                placeholder="Find your favourites..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                aria-label="Search groceries"
              />
              <kbd>⌘ K</kbd>
            </label>
          </div>

          <div className="category-row" aria-label="Product categories">
            {categories.map((item) => (
              <button
                className={`category-chip ${category === item.name ? "selected" : ""}`}
                key={item.name}
                onClick={() => setCategory(item.name)}
                type="button"
              >
                <span>{item.emoji}</span>{item.name}
              </button>
            ))}
            <span className="category-note">Picked fresh, just for you <span>✦</span></span>
          </div>

          {error && <div className="error-banner" role="alert">{error}<button onClick={() => setError("")}>Dismiss</button></div>}

          {order && (
            <section className="order-success" aria-live="polite">
              <div className="success-check">✓</div>
              <div><span className="eyebrow">IT’S OFFICIALLY ON ITS WAY</span><h3>Your basket is in good hands.</h3>
                <p>Order <strong>#{order.id}</strong> · Arriving in 10–15 mins · {money(order.total)}</p></div>
              <button type="button" onClick={() => setOrder(null)} aria-label="Dismiss order confirmation">×</button>
            </section>
          )}

          {loading ? (
            <div className="loading-state"><span className="loader" />Picking out the good stuff...</div>
          ) : products.length ? (
            <div className="product-grid">
              {products.map((product) => (
                <article className="product-card" key={product.id}>
                  <div className={`product-art ${product.color}`}>
                    <span className="product-tag">{product.tag}</span>
                    <img
                      className="product-photo"
                      src={imagePath(productImages[product.id])}
                      alt={product.name}
                      onError={(event) => restoreIllustration(event, productImages[product.id])}
                    />
                    <button className="heart-button" aria-label={`Save ${product.name}`} type="button">♡</button>
                  </div>
                  <div className="product-info">
                    <div className="product-category">{product.category} <span>·</span> {product.unit}</div>
                    <h3>{product.name}</h3>
                    <p className="product-description">{product.description}</p>
                    <div className="product-rating"><span>★</span> {product.rating} <i>·</i> Fresh today</div>
                    <div className="product-buy-row">
                      <div className="price"><strong>{money(product.price)}</strong><del>{money(product.mrp)}</del></div>
                      {quantities[product.id] ? (
                        <div className="quantity-control">
                          <button type="button" aria-label={`Remove one ${product.name}`} onClick={() => changeQuantity(product.id, quantities[product.id] - 1)}>−</button>
                          <span>{quantities[product.id]}</span>
                          <button type="button" aria-label={`Add one ${product.name}`} onClick={() => changeQuantity(product.id, quantities[product.id] + 1)}>+</button>
                        </div>
                      ) : (
                        <button className="add-button" type="button" onClick={() => addItem(product.id)}>ADD <span>+</span></button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-state"><span>🧺</span><h3>No matching fresh picks</h3><p>Try another search or category.</p></div>
          )}

          <div className="bottom-promise">
            <div className="promise-seal">✳</div>
            <div><strong>Good food should feel good.</strong><span>Thoughtfully sourced from the farms and makers around you.</span></div>
            <span className="promise-arrow">↗</span>
          </div>
        </section>
      </main>

      <footer className="footer">
        <a className="brand footer-brand" href="#"><span className="brand-mark">d</span><span>dash<span className="brand-accent">basket</span></span></a>
        <span>Good things, in a dash. <span>✳</span></span>
        <span className="service-status"><i /> All systems fresh</span>
      </footer>

      {notice && <div className="toast" role="status">✳ &nbsp;{notice}</div>}

      <div className="chat-widget">
        {chatOpen && (
          <section className="chat-panel" aria-label="DashBasket shopping assistant">
            <header className="chat-header">
              <span className="chat-avatar">d</span>
              <div className="chat-title"><strong>Your DashBasket buddy</strong><small><i /> Here for your fresh picks</small></div>
              <button className="chat-new-button" type="button" onClick={startNewChat} aria-label="Start a new chat">↺</button>
              <button className="chat-close-button" type="button" onClick={() => setChatOpen(false)} aria-label="Close chat">×</button>
            </header>
            <div className="chat-messages" aria-live="polite">
              <div className="chat-welcome">
                <span>✳ A little help, fresh from the basket</span>
                <p>Hi there! Looking for something tasty? I can help you find a fresh favourite.</p>
              </div>
              {chatMessages.map((message, index) => (
                <div className={`chat-message ${message.role}`} key={`${index}-${message.role}`}>
                  {message.content}
                </div>
              ))}
              {chatBusy && <div className="chat-typing" role="status"><i /><i /><i /><span>Finding a fresh answer…</span></div>}
              {chatMessages.length === 0 && (
                <div className="chat-suggestions">
                  {chatSuggestions.map((suggestion) => (
                    <button key={suggestion} type="button" onClick={() => sendChat(undefined, suggestion)}>
                      {suggestion}<span>↗</span>
                    </button>
                  ))}
                </div>
              )}
              {chatError && <p className="chat-error" role="alert">{chatError}</p>}
              <div ref={chatEndRef} />
            </div>
            <form className="chat-compose" onSubmit={sendChat}>
              <input
                type="text"
                maxLength={1200}
                value={chatDraft}
                onChange={(event) => setChatDraft(event.target.value)}
                placeholder="Ask me about the good stuff..."
                aria-label="Message the shopping assistant"
                disabled={chatBusy}
              />
              <button type="submit" disabled={chatBusy || !chatDraft.trim()} aria-label="Send message">↑</button>
            </form>
            <div className="chat-disclaimer">Your basket buddy can suggest items, but can’t place orders.</div>
          </section>
        )}
        <button
          className={`chat-launcher ${chatOpen ? "is-open" : ""}`}
          type="button"
          onClick={() => setChatOpen((open) => !open)}
          aria-label={chatOpen ? "Close shopping assistant" : "Chat with your shopping assistant"}
          aria-expanded={chatOpen}
        >
          {chatOpen ? "×" : <><span className="launcher-spark">✳</span><span className="launcher-label">Need a hand?</span></>}
        </button>
      </div>

      {cartOpen && (
        <div className="drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setCartOpen(false); }}>
          <aside className="cart-drawer" aria-label="Your basket">
            <div className="drawer-heading"><div><span className="eyebrow">YOUR GOOD STUFF</span><h2>My basket <span>({cart.item_count})</span></h2></div>
              <button className="close-button" type="button" onClick={() => setCartOpen(false)} aria-label="Close basket">×</button></div>
            <div className="cart-delivery"><span>◷</span><div><strong>10–15 min delivery</strong><small>Freshness is on its way</small></div><b>↗</b></div>
            <div className="cart-items">
              {cart.items.length ? cart.items.map((item) => (
                <div className="cart-line" key={item.id}>
                  <div className={`cart-emoji ${item.color}`}>
                    <img
                      src={imagePath(productImages[item.id])}
                      alt=""
                      onError={(event) => restoreIllustration(event, productImages[item.id])}
                    />
                  </div>
                  <div className="cart-line-info"><strong>{item.name}</strong><small>{item.unit}</small>
                    <div className="quantity-control compact">
                      <button type="button" onClick={() => changeQuantity(item.id, item.quantity - 1)} aria-label={`Remove one ${item.name}`}>−</button>
                      <span>{item.quantity}</span>
                      <button type="button" onClick={() => changeQuantity(item.id, item.quantity + 1)} aria-label={`Add one ${item.name}`}>+</button>
                    </div>
                  </div>
                  <strong className="cart-line-price">{money(item.line_total)}</strong>
                </div>
              )) : <div className="cart-empty"><span>🧺</span><h3>Your basket’s taking a breather</h3><p>Add a few fresh favourites to get going.</p><button type="button" onClick={() => setCartOpen(false)}>Explore the good stuff</button></div>}
            </div>
            {cart.items.length > 0 && (
              <form className="checkout" onSubmit={placeOrder}>
                <div className="checkout-field"><label htmlFor="delivery-address">DELIVER TO</label><input id="delivery-address" value={address} onChange={(event) => setAddress(event.target.value)} minLength="5" required /></div>
                <div className="checkout-field"><label htmlFor="payment-method">PAYMENT</label><select id="payment-method" value={paymentMethod} onChange={(event) => setPaymentMethod(event.target.value)}><option value="upi">UPI · pay securely</option><option value="card">Card · pay securely</option><option value="cod">Cash on delivery</option></select></div>
                <div className="bill-row"><span>Subtotal</span><span>{money(cart.subtotal)}</span></div>
                <div className="bill-row"><span>Delivery</span><span>{deliveryFee ? money(deliveryFee) : <b>FREE</b>}</span></div>
                {cart.subtotal > 0 && cart.subtotal < 299 && <p className="free-delivery-hint">Add {money(299 - cart.subtotal)} more for free delivery.</p>}
                <div className="bill-row bill-total"><strong>Total</strong><strong>{money(cart.subtotal + deliveryFee)}</strong></div>
                {error && <p className="checkout-error" role="alert">{error}</p>}
                <button className="checkout-button" type="submit" disabled={busy || !address.trim()}>{busy ? "Placing your order…" : <>Place order <span>{money(cart.subtotal + deliveryFee)} &nbsp;↗</span></>}</button>
                <p className="secure-note">🔒 &nbsp;Safe, secure & seriously fresh.</p>
              </form>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

export default App;
