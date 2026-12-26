import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';

const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('twiggy_token') || '');
  const [profile, setProfile] = useState({
    city: 'Bengaluru',
    diet: 'veg',
    allergens: 'peanuts',
    budget: 500,
  });

  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hi, I am Genie. Tell me what you want to eat (e.g., "spicy South Indian under ₹300, no peanuts") and I will safely find options and preview your order before placing it.',
      tool_calls: [],
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [cart, setCart] = useState({ items: [], total_amount: 0, restaurant_name: null });
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (token) refreshCart(token);
  }, [token]);

  async function startSession(e) {
    e.preventDefault();
    const res = await fetch(`${API_BASE}/api/eval/token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        city: profile.city,
        diet: profile.diet,
        allergens: profile.allergens.split(',').map((a) => a.trim()).filter(Boolean),
        budget: Number(profile.budget) || 500,
      }),
    });
    const data = await res.json();
    if (data.token) {
      localStorage.setItem('twiggy_token', data.token);
      setToken(data.token);
    }
  }

  async function refreshCart(activeToken = token) {
    if (!activeToken) return;
    const res = await fetch(`${API_BASE}/api/cart`, {
      headers: { Authorization: `Bearer ${activeToken}` },
    });
    if (res.ok) setCart(await res.json());
  }

  async function clearCart() {
    await fetch(`${API_BASE}/api/cart`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    });
    refreshCart();
  }

  async function sendMessage(e) {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const nextMessages = [...messages, { role: 'user', content: input.trim(), tool_calls: [] }];
    setMessages(nextMessages);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          messages: nextMessages.map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      const data = await res.json();
      setMessages([
        ...nextMessages,
        {
          role: 'assistant',
          content: data.reply || data.detail || 'Something went wrong.',
          tool_calls: data.tool_calls || [],
        },
      ]);
      await refreshCart();
    } catch (err) {
      setMessages([
        ...nextMessages,
        { role: 'assistant', content: `Network error: ${err.message}`, tool_calls: [] },
      ]);
    } finally {
      setLoading(false);
    }
  }

  if (!token) {
    return (
      <div className="login-wrap">
        <form className="login-card" onSubmit={startSession}>
          <h1>Twiggy Genie</h1>
          <p className="muted">Set your dining profile to start an isolated MCP-backed session.</p>
          <label>City
            <input value={profile.city} onChange={(e) => setProfile({ ...profile, city: e.target.value })} />
          </label>
          <label>Diet
            <select value={profile.diet} onChange={(e) => setProfile({ ...profile, diet: e.target.value })}>
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-veg</option>
            </select>
          </label>
          <label>Allergens (comma-separated)
            <input value={profile.allergens} onChange={(e) => setProfile({ ...profile, allergens: e.target.value })} />
          </label>
          <label>Budget (INR)
            <input type="number" value={profile.budget} onChange={(e) => setProfile({ ...profile, budget: e.target.value })} />
          </label>
          <button type="submit" className="btn-primary">Start Genie</button>
        </form>
      </div>
    );
  }

  return (
    <div className="layout">
      <main className="chat-pane">
        <header className="pane-header">
          <div>
            <strong>Twiggy Genie</strong>
            <span className="badge">{profile.city} · {profile.diet}</span>
          </div>
          <button className="btn-ghost" onClick={() => { localStorage.removeItem('twiggy_token'); setToken(''); }}>
            New Session
          </button>
        </header>

        <div className="messages">
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              <div className="msg-body"><ReactMarkdown>{m.content}</ReactMarkdown></div>
              {m.tool_calls && m.tool_calls.length > 0 && (
                <div className="traces">
                  {m.tool_calls.map((tc, j) => (
                    <details key={j} className={`trace ${tc.ok ? 'ok' : 'err'}`}>
                      <summary>
                        <span>{tc.ok ? '✓' : '✕'}</span> <code>{tc.tool}</code>
                      </summary>
                      <pre>{JSON.stringify({ args: tc.args, result: tc.result }, null, 2)}</pre>
                    </details>
                  ))}
                </div>
              )}
            </div>
          ))}
          {loading && <div className="msg assistant muted">Thinking & calling tools...</div>}
          <div ref={endRef} />
        </div>

        <form className="composer" onSubmit={sendMessage}>
          <input
            placeholder="e.g. Order something spicy under ₹300, no peanuts..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
          />
          <button type="submit" className="btn-primary" disabled={loading}>Send</button>
        </form>
      </main>

      <aside className="cart-pane">
        <header className="pane-header">
          <strong>Live Cart</strong>
          <button className="btn-ghost" onClick={refreshCart}>Refresh</button>
        </header>

        {cart.restaurant_name && <div className="cart-rest">{cart.restaurant_name}</div>}

        <div className="cart-items">
          {cart.items.length === 0 ? (
            <p className="muted">Your cart is empty.</p>
          ) : (
            cart.items.map((item) => (
              <div key={item.dish_id} className="cart-row">
                <div>
                  <div className="item-name">{item.name}</div>
                  <div className="muted">Qty {item.quantity} × ₹{item.unit_price}</div>
                </div>
                <strong>₹{item.subtotal}</strong>
              </div>
            ))
          )}
        </div>

        <footer className="cart-footer">
          <div className="total-row">
            <span>Total</span>
            <strong>₹{cart.total_amount}</strong>
          </div>
          {cart.over_budget && (
            <div className="warn">Exceeds your ₹{cart.user_budget} budget</div>
          )}
          {cart.items.length > 0 && (
            <button className="btn-ghost full" onClick={clearCart}>Clear Cart</button>
          )}
        </footer>
      </aside>
    </div>
  );
}

