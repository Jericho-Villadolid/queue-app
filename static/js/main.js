// Shared form, accessibility and polling helpers.
console.log('BiteLine app loaded');
const joinForm = document.getElementById('join-form');
if (joinForm) {
  const button = joinForm.querySelector('button[type=submit]'), originalText = button.textContent.trim();
  joinForm.addEventListener('submit',event=>{
    if (button.disabled) { event.preventDefault(); return; }
    button.disabled = true; button.textContent = 'Getting your ticket…'; joinForm.setAttribute('aria-busy','true');
  });
  window.addEventListener('pageshow',()=>{
    if (!joinForm.hasAttribute('aria-busy')) return;
    button.disabled = joinForm.dataset.canJoin === 'false';
    button.textContent = button.disabled ? (joinForm.dataset.eventState || 'Queue closed') : (button.dataset.joinLabel || originalText);
    joinForm.removeAttribute('aria-busy');
  });
}
const skipLink = document.querySelector('a[href="#main"]'), mainContent = document.getElementById('main');
if (skipLink && mainContent) skipLink.addEventListener('click',()=>mainContent.focus());
const invalidField = document.querySelector('#join-form .is-invalid'); if (invalidField) invalidField.focus();
const leaveModal = document.getElementById('leaveModal');
if (leaveModal) leaveModal.addEventListener('shown.bs.modal',()=>document.getElementById('stay-in-queue')?.focus());
for (const popup of document.querySelectorAll('.flash-popup')) {
  if (!['success','info'].includes(popup.dataset.flashCategory)) continue;
  function dismissWhenIdle() {
    if (!popup.isConnected) return;
    if (popup.matches(':hover') || popup.contains(document.activeElement)) { setTimeout(dismissWhenIdle,1000); return; }
    if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(popup).close();
  }
  setTimeout(dismissWhenIdle,8000);
}
function setText(element,value) { if (element && element.textContent !== value) element.textContent = value; }
function startPolling(refresh) {
  let pending = false;
  async function tick() { if (pending) return; pending = true; try { await refresh(); } catch (err) { console.warn('Could not refresh page data',err); } finally { pending = false; } }
  tick(); return setInterval(tick,10000);
}
// Delegation survives live dashboard replacement.
document.addEventListener('submit',event=>{
  const form = event.target;
  if (form.matches('form[data-confirm]') && !window.confirm(form.dataset.confirm)) { event.preventDefault(); event.stopImmediatePropagation(); }
},true);
