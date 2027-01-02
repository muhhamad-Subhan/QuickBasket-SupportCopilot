(() => {
  'use strict';

  const byId = (id) => document.getElementById(id);
  const views = { login: byId('login-view'), signup: byId('signup-view'), chat: byId('chat-view'), tickets: byId('tickets-view'), shop: byId('shop-view') };
  let token = null;
  let customerName = '';
  let chatId = newChatId();
  let activeStream = null;
  let activeSend = null;
  const cart = new Map();

  byId('help').onclick = () => document.querySelector('dialog').showModal();
  byId('reveal').onclick = () => {
    const visible = byId('last4').type === 'password';
    byId('last4').type = visible ? 'text' : 'password';
    byId('reveal').setAttribute('aria-pressed', String(visible));
  };
  byId('demo').onclick = () => {
    byId('customer-id').value = 'C-101';
    byId('last4').value = '4567';
    byId('login-form').requestSubmit();
  };
  document.querySelectorAll('.suggestions button').forEach(button => {
    button.onclick = () => {
      byId('message-input').value = button.textContent;
      byId('chat-form').requestSubmit();
    };
  });

  function newChatId() {
    return globalThis.crypto?.randomUUID?.() || `chat-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  }

  function showView(name) {
    document.body.dataset.view = name;
    for (const [key, view] of Object.entries(views)) view.hidden = key !== name;
  }

  async function api(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body) headers['Content-Type'] = 'application/json';
    if (token) headers.Authorization = `Bearer ${token}`;
    const response = await fetch(path, { ...options, headers });
    let data = {};
    try { data = await response.json(); } catch { /* keep empty response */ }
    if (!response.ok) throw new Error(data.detail || 'Request failed. Please try again.');
    return data;
  }

  function addMessage(role, text, ticket = null) {
    const article = document.createElement('article');
    article.className = `message ${role}`;
    const paragraph = document.createElement('p');
    paragraph.textContent = text;
    article.append(paragraph);
    if (ticket?.ticket_id) {
      const ticketLine = document.createElement('div');
      ticketLine.className = 'ticket-notice';
      ticketLine.textContent = `Ticket ${ticket.ticket_id} · ${ticket.status}`;
      article.append(ticketLine);
    }
    byId('messages').append(article);
    byId('messages').scrollTop = byId('messages').scrollHeight;
  }

  async function sendMessage(message) {
    const form = byId('chat-form');
    const send = byId('send-button');
    const typing = byId('typing-indicator');
    const error = byId('chat-error');
    send.disabled = true;
    typing.hidden = false;
    error.hidden = true;
    addMessage('customer', message);
    const controller = new AbortController();
    activeStream = controller;
    let assistantArticle = null;
    let assistantText = null;
    try {
      const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ chat_id: chatId, message }),
        signal: controller.signal,
      });
      if (!response.ok) {
        let problem = {};
        try { problem = await response.json(); } catch { /* use the default */ }
        throw new Error(problem.detail || 'Could not get a reply. Please try again.');
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let finished = false;
      const handleFrame = (frame) => {
        for (const line of frame.split('\n')) {
          if (!line.startsWith('data: ')) continue;
          const event = JSON.parse(line.slice(6));
          if (event.type === 'delta') {
            if (!assistantArticle) {
              assistantArticle = document.createElement('article');
              assistantArticle.className = 'message assistant';
              assistantText = document.createElement('p');
              assistantArticle.append(assistantText);
              byId('messages').append(assistantArticle);
            }
            assistantText.textContent += event.text;
            byId('messages').scrollTop = byId('messages').scrollHeight;
          } else if (event.type === 'done') {
            if (!assistantArticle) {
              addMessage('assistant', event.reply || '');
              assistantArticle = byId('messages').lastElementChild;
            } else {
              assistantText.textContent = event.reply || assistantText.textContent;
            }
            if (event.ticket?.ticket_id) {
              const ticketLine = document.createElement('div');
              ticketLine.className = 'ticket-notice';
              ticketLine.textContent = `Ticket ${event.ticket.ticket_id} · ${event.ticket.status}`;
              assistantArticle.append(ticketLine);
            }
            finished = true;
          } else if (event.type === 'error') {
            throw new Error(event.detail || 'Could not finish that reply. Please try again.');
          }
        }
      };
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split('\n\n');
        buffer = frames.pop() || '';
        for (const frame of frames) handleFrame(frame);
      }
      buffer += decoder.decode();
      if (buffer.trim()) handleFrame(buffer);
      if (!finished && !controller.signal.aborted) throw new Error('The reply stream ended early. Please try again.');
    } catch (problem) {
      if (problem.name !== 'AbortError') {
        error.textContent = problem.message || 'Could not send your message. Please try again.';
        error.hidden = false;
      }
    } finally {
      typing.hidden = true;
      send.disabled = false;
      if (activeStream === controller) activeStream = null;
      if (form.isConnected) byId('message-input').focus();
    }
  }

  byId('login-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = byId('login-button');
    const error = byId('login-error');
    button.disabled = byId('demo').disabled = true;
    error.hidden = true;
    try {
      const result = await api('/api/login', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: byId('customer-id').value.trim(),
          last4: byId('last4').value.trim(),
        }),
      });
      token = result.token;
      customerName = result.name;
      cart.clear();
      byId('welcome-line').textContent = `Hello, ${customerName}`;
      byId('messages').replaceChildren();
      chatId = newChatId();
      showView('chat');
      byId('message-input').focus();
    } catch (problem) {
      error.textContent = problem.message || 'Could not log in. Check your details and try again.';
      error.hidden = false;
    } finally {
      button.disabled = byId('demo').disabled = false;
    }
  });

  byId('show-signup').addEventListener('click', () => {
    byId('signup-error').hidden = true;
    byId('signup-success').hidden = true;
    showView('signup');
    byId('signup-name').focus();
  });

  byId('show-login').addEventListener('click', () => {
    byId('login-error').hidden = true;
    showView('login');
    byId('customer-id').focus();
  });

  byId('signup-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = byId('signup-button');
    const error = byId('signup-error');
    const phone = byId('signup-phone').value.trim();
    button.disabled = true;
    error.hidden = true;
    try {
      const result = await api('/api/signup', {
        method: 'POST',
        body: JSON.stringify({
          name: byId('signup-name').value.trim(),
          phone,
          area: byId('signup-area').value.trim(),
        }),
      });
      byId('login-error').hidden = true;
      byId('last4').type = 'password';
      byId('reveal').setAttribute('aria-pressed', 'false');
      byId('customer-id').value = result.customer_id;
      byId('last4').value = phone.replace(/\D/g, '').slice(-4);
      byId('signup-form').reset();
      byId('signup-success').textContent = `Account created. Your customer ID is ${result.customer_id}. Log in below.`;
      byId('signup-success').hidden = false;
      showView('login');
      byId('customer-id').focus();
    } catch (problem) {
      error.textContent = problem.message || 'Could not create your account. Please try again.';
      error.hidden = false;
    } finally {
      button.disabled = false;
    }
  });

  byId('chat-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const input = byId('message-input');
    const message = input.value.trim();
    if (!message || byId('send-button').disabled) return;
    input.value = '';
    activeSend = sendMessage(message);
    await activeSend;
    activeSend = null;
  });

  byId('message-input').addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      byId('chat-form').requestSubmit();
    }
  });

  byId('talk-to-person').addEventListener('click', async () => {
    if (activeStream) {
      activeStream.abort();
      if (activeSend) await activeSend;
      chatId = newChatId();
    }
    activeSend = sendMessage('I would like to talk to a person.');
    await activeSend;
    activeSend = null;
  });

  byId('new-chat').addEventListener('click', () => {
    chatId = newChatId();
    byId('messages').replaceChildren();
    byId('chat-error').hidden = true;
    showView('chat');
    byId('message-input').focus();
  });

  byId('my-tickets').addEventListener('click', async () => {
    const list = byId('ticket-list');
    const error = byId('tickets-error');
    list.replaceChildren();
    error.hidden = true;
    try {
      const result = await api('/api/tickets');
      if (!result.tickets?.length) {
        const empty = document.createElement('p');
        empty.className = 'empty-state';
        empty.textContent = 'You do not have any tickets yet.';
        list.append(empty);
      }
      for (const ticket of result.tickets || []) {
        const card = document.createElement('article');
        card.className = 'ticket-card';
        const heading = document.createElement('h3');
        heading.textContent = `${ticket.ticket_id} · ${ticket.status}`;
        card.append(heading);
        const summary = document.createElement('p');
        summary.textContent = ticket.summary || '';
        card.append(summary);
        if (ticket.staff_reply) {
          const reply = document.createElement('p');
          reply.textContent = `Staff reply: ${ticket.staff_reply}`;
          card.append(reply);
        }
        list.append(card);
      }
      showView('tickets');
    } catch (problem) {
      error.textContent = problem.message || 'Could not load your tickets. Please try again.';
      error.hidden = false;
      showView('tickets');
    }
  });

  function renderCart(products) {
    const list = byId('cart-list');
    list.replaceChildren();
    let total = 0;
    for (const [sku, qty] of cart) {
      const product = products.find((entry) => entry.sku === sku);
      if (!product) continue;
      const line = document.createElement('div');
      line.className = 'cart-line';
      const detail = document.createElement('span');
      detail.textContent = `${product.name} · Rs ${product.price * qty}`;
      const quantity = document.createElement('input');
      quantity.type = 'number';
      quantity.min = '0';
      quantity.max = '20';
      quantity.value = String(qty);
      quantity.setAttribute('aria-label', `Quantity of ${product.name}`);
      quantity.addEventListener('change', () => {
        const next = Math.min(20, Math.max(0, Number(quantity.value) || 0));
        if (next === 0) cart.delete(sku);
        else cart.set(sku, next);
        renderProducts(products);
        renderCart(products);
      });
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'text-button remove-item';
      remove.textContent = 'Remove';
      remove.setAttribute('aria-label', `Remove ${product.name} from basket`);
      remove.addEventListener('click', () => {
        cart.delete(sku);
        renderProducts(products);
        renderCart(products);
      });
      line.append(detail, quantity, remove);
      list.append(line);
      total += product.price * qty;
    }
    const fee = total >= 5000 ? 0 : (total ? 150 : 0);
    if (total) {
      const subtotal = document.createElement('p');
      subtotal.className = 'cart-total';
      subtotal.textContent = `Subtotal Rs ${total} · Delivery Rs ${fee} · Total Rs ${total + fee}`;
      list.append(subtotal);
    } else {
      const empty = document.createElement('p');
      empty.className = 'empty-state';
      empty.textContent = 'Your basket is empty.';
      list.append(empty);
    }
    byId('place-order').disabled = cart.size === 0;
  }

  function renderProducts(products) {
    const list = byId('product-list');
    list.replaceChildren();
    for (const product of products) {
      const card = document.createElement('article');
      card.className = 'product-card';
      const title = document.createElement('h4');
      title.textContent = `${product.name} · ${product.sku}`;
      const detail = document.createElement('p');
      detail.textContent = `${product.category} · Rs ${product.price} · ${product.in_stock ? 'In stock' : 'Out of stock'}`;
      const add = document.createElement('button');
      add.type = 'button';
      add.className = 'quiet-button';
      add.textContent = cart.has(product.sku) ? `Add one (${cart.get(product.sku)})` : 'Add to basket';
      add.disabled = !product.in_stock || (cart.get(product.sku) || 0) >= 20;
      add.addEventListener('click', () => {
        cart.set(product.sku, Math.min(20, (cart.get(product.sku) || 0) + 1));
        renderProducts(products);
        renderCart(products);
      });
      card.append(title, detail, add);
      list.append(card);
    }
    renderCart(products);
  }

  function renderShopOrders(orders) {
    const list = byId('shop-order-list');
    list.replaceChildren();
    if (!orders.length) {
      const empty = document.createElement('p');
      empty.className = 'empty-state';
      empty.textContent = 'You have not placed any orders yet.';
      list.append(empty);
      return;
    }
    for (const order of orders) {
      const card = document.createElement('article');
      card.className = 'ticket-card shop-order-card';
      const heading = document.createElement('h4');
      const statusLabels = {
        placed: 'Order received', packed: 'Being packed', out_for_delivery: 'On the way',
        delivered: 'Delivered', cancelled: 'Cancelled',
      };
      heading.textContent = `${order.order_id} · ${statusLabels[order.status] || order.status} · Rs ${order.total}`;
      heading.className = 'order-heading';
      card.append(heading);
      const lines = document.createElement('div');
      lines.className = 'shop-order-lines';
      for (const item of order.items || []) {
        const row = document.createElement('p');
        row.className = 'order-item-row';
        row.textContent = `${item.name} (${item.sku}) · Qty ${item.qty} · Rs ${item.price} each`;
        lines.append(row);
      }
      card.append(lines);
      const actions = document.createElement('div');
      actions.className = 'order-actions';
      const cancel = document.createElement('button');
      cancel.type = 'button';
      cancel.className = 'quiet-button';
      cancel.textContent = 'Request cancellation';
      cancel.disabled = order.status !== 'placed';
      const notice = document.createElement('p');
      notice.className = 'shop-order-notice';
      notice.setAttribute('role', 'status');
      notice.hidden = true;
      cancel.addEventListener('click', async () => {
        cancel.disabled = true;
        cancel.textContent = 'Sending request…';
        notice.className = 'shop-order-notice';
        notice.textContent = '';
        notice.hidden = true;
        try {
          const result = await api(`/api/shop/orders/${encodeURIComponent(order.order_id)}/cancel`, { method: 'POST' });
          notice.textContent = `Request sent. Ticket ${result.ticket_id} is ${result.status}. Your order remains ${result.order_status} until staff review.`;
          notice.hidden = false;
          cancel.textContent = 'Request sent';
        } catch (problem) {
          notice.className = 'shop-order-notice error-message';
          notice.textContent = problem.message || 'Could not send the cancellation request.';
          notice.hidden = false;
          cancel.disabled = false;
          cancel.textContent = 'Try cancellation again';
        }
      });
      actions.append(cancel);
      card.append(actions, notice);
      list.append(card);
    }
  }

  async function loadShop() {
    const error = byId('shop-error');
    error.hidden = true;
    try {
      const [productResult, orderResult] = await Promise.all([
        api('/api/shop/products'), api('/api/shop/orders'),
      ]);
      renderProducts(productResult.products || []);
      renderShopOrders(orderResult.orders || []);
      showView('shop');
    } catch (problem) {
      error.className = 'error-message';
      error.textContent = problem.message || 'Could not load the shop.';
      error.hidden = false;
      showView('shop');
    }
  }

  byId('shop').addEventListener('click', loadShop);
  byId('shop-back').addEventListener('click', () => showView('chat'));
  byId('place-order').addEventListener('click', async () => {
    byId('shop-error').hidden = true;
    try {
      const result = await api('/api/shop/orders', {
        method: 'POST',
        body: JSON.stringify({ items: [...cart].map(([sku, qty]) => ({ sku, qty })) }),
      });
      cart.clear();
      await loadShop();
      byId('shop-error').className = 'success-message shop-notice';
      byId('shop-error').textContent = `Order ${result.order.order_id} placed. Total Rs ${result.order.total}.`;
      byId('shop-error').hidden = false;
    } catch (problem) {
      byId('shop-error').className = 'error-message';
      byId('shop-error').textContent = problem.message || 'Could not place this order.';
      byId('shop-error').hidden = false;
    }
  });

  byId('back-to-chat').addEventListener('click', () => showView('chat'));
  byId('logout').addEventListener('click', async () => {
    try { await api('/api/logout', { method: 'POST' }); }
    catch { /* clear local session even if the server is unavailable */ }
    token = null;
    customerName = '';
    cart.clear();
    chatId = newChatId();
    byId('messages').replaceChildren();
    byId('login-form').reset();
    byId('chat-form').reset();
    byId('signup-success').hidden = true;
    byId('last4').type = 'password';
    byId('reveal').setAttribute('aria-pressed', 'false');
    showView('login');
    byId('customer-id').focus();
  });

  showView('login');
})();
