// Served at /static/js/main.js and linked from templates/base.html.
console.log("BiteLine app loaded");

// Prevent duplicate join submissions.
const joinForm = document.getElementById("join-form");
if (joinForm) {
  const button = joinForm.querySelector("button[type=submit]");
  const originalText = button.textContent.trim();
  joinForm.addEventListener("submit", (event) => {
    if (button.disabled) {
      event.preventDefault();
      return;
    }
    button.disabled = true;
    button.textContent = "Getting your ticket…";
    joinForm.setAttribute("aria-busy", "true");
  });
  window.addEventListener("pageshow", () => {
    if (!joinForm.hasAttribute("aria-busy")) return;
    button.disabled = joinForm.dataset.canJoin === "false";
    button.textContent = button.disabled ? (joinForm.dataset.eventState || "Queue closed") : (button.dataset.joinLabel || originalText);
    joinForm.removeAttribute("aria-busy");
  });
}

// Keyboard accessibility.
const skipLink = document.querySelector('a[href="#main"]');
const mainContent = document.getElementById("main");
if (skipLink && mainContent) {
  skipLink.addEventListener("click", () => mainContent.focus());
}
const invalidField = document.querySelector("#join-form .is-invalid");
if (invalidField) invalidField.focus();

const leaveModal = document.getElementById("leaveModal");
if (leaveModal) {
  leaveModal.addEventListener("shown.bs.modal", () => {
    const stayButton = document.getElementById("stay-in-queue");
    if (stayButton) stayButton.focus();
  });
}
// Flash feedback must not move focus or scroll the page.
// Keep warnings/errors visible; dismiss informational messages after 8 seconds.
for (const popup of document.querySelectorAll(".flash-popup")) {
  if (!["success", "info"].includes(popup.dataset.flashCategory)) continue;
  function dismissWhenIdle() {
    if (!popup.isConnected) return;
    if (popup.matches(":hover") || popup.contains(document.activeElement)) {
      window.setTimeout(dismissWhenIdle, 1000);
      return;
    }
    if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(popup).close();
  }
  window.setTimeout(dismissWhenIdle, 8000);
}


// Shared live polling: keep requests sequential and avoid unnecessary DOM writes.
function setText(element, value) {
  if (element && element.textContent !== value) element.textContent = value;
}

function startPolling(refresh) {
  let pending = false;
  async function tick() {
    if (pending) return;
    pending = true;
    try { await refresh(); }
    catch (err) { console.warn("Could not refresh page data", err); }
    finally { pending = false; }
  }
  tick();
  return setInterval(tick, 10000);
}
