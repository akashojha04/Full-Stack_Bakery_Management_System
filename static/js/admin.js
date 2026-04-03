function e(id){return document.getElementById(id)}

async function fetchAdminData(){
  const [itemResp, orderResp] = await Promise.all([fetch('/api/admin/items'), fetch('/api/admin/orders')]);
  const items = (await itemResp.json()).items;
  const orders = (await orderResp.json()).orders;
  renderAdminItems(items);
  renderAdminOrders(orders);
}

function renderAdminItems(items){
  const body = e('item-table-body');
  body.innerHTML = items.map(item => `
    <tr>
      <td>${item.id}</td>
      <td>${item.name}</td>
      <td>${item.category}</td>
      <td>$${item.price.toFixed(2)}</td>
      <td>${item.available ? 'Yes' : 'No'}</td>
      <td>
        <button data-edit="${item.id}">Edit</button>
        <button data-delete="${item.id}">Delete</button>
      </td>
    </tr>`).join('');

  body.querySelectorAll('button[data-edit]').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      const item = items.find(i=>i.id===Number(btn.dataset.edit));
      if(!item) return;
      e('item-id').value=item.id;
      e('item-name').value=item.name;
      e('item-category').value=item.category;
      e('item-price').value=item.price;
      e('item-description').value=item.description || '';
      e('item-image').value=item.image || '';
      e('item-available').checked=!!item.available;
    });
  });
  body.querySelectorAll('button[data-delete]').forEach(btn=>{
    btn.addEventListener('click', async ()=>{
      if(!confirm('Delete this item?')) return;
      await fetch(`/api/admin/item/${btn.dataset.delete}`, { method:'DELETE'});
      showAdminMessage('Item deleted', false);
      fetchAdminData();
    });
  });
}

function renderAdminOrders(orders){
  const body = e('order-table-body');
  body.innerHTML = orders.map(order => `
    <tr>
      <td>${order.id}</td>
      <td>$${order.total.toFixed(2)}</td>
      <td>
        <select data-order="${order.id}" class="order-status-select">
          <option value="Placed" ${order.status==='Placed' ? 'selected' : ''}>Placed</option>
          <option value="Preparing" ${order.status==='Preparing' ? 'selected' : ''}>Preparing</option>
          <option value="Ready" ${order.status==='Ready' ? 'selected' : ''}>Ready</option>
          <option value="Delivered" ${order.status==='Delivered' ? 'selected' : ''}>Delivered</option>
        </select>
      </td>
      <td>${new Date(order.created_at).toLocaleString()}</td>
      <td>${order.customer_name || 'Guest'}</td>
      <td><button data-update="${order.id}">Update</button></td>
    </tr>`).join('');

  body.querySelectorAll('button[data-update]').forEach(btn=>{
    btn.addEventListener('click', async ()=>{
      const id = btn.dataset.update;
      const statusEl = body.querySelector(`select[data-order="${id}"]`);
      const newStatus = statusEl ? statusEl.value : null;
      if(!newStatus) return;

      const resp = await fetch(`/api/admin/order/${id}`, {
        method: 'PATCH',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ status: newStatus })
      });

      if(resp.ok){
        showAdminMessage(`Order ${id} status updated to ${newStatus}`, false);
        fetchAdminData();
      } else {
        showAdminMessage('Unable to update order status', true);
      }
    });
  });
}

function setupAdminEvents(){
  e('admin-item-form').addEventListener('submit', async (evt)=>{
    evt.preventDefault();
    const payload = {
      id: e('item-id').value || null,
      name: e('item-name').value.trim(),
      category: e('item-category').value.trim(),
      price: Number(e('item-price').value),
      description: e('item-description').value.trim(),
      image: e('item-image').value.trim(),
      available: e('item-available').checked
    };

    const resp = await fetch('/api/admin/item', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)
    });
    if(!resp.ok){
      const err=await resp.json();
      showAdminMessage(err.error || 'Fail', true);
      return;
    }
    showAdminMessage('Saved item', false);
    e('admin-item-form').reset();
    e('item-id').value='';
    fetchAdminData();
  });

  e('btn-clear').addEventListener('click', ()=>{
    e('admin-item-form').reset();
    e('item-id').value='';
  });
}

function showAdminMessage(msg, isError=false){
  const el = e('admin-message');
  el.textContent = msg;
  el.style.color = isError ? '#c53030' : '#2f855a';
  setTimeout(()=>el.textContent='', 5000);
}

window.addEventListener('DOMContentLoaded', ()=>{
  setupAdminEvents();
  fetchAdminData();
});
