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
    button.disabled = false;
    button.textContent = originalText;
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

const staffFeedback = document.getElementById("staff-feedback");

if (staffFeedback) staffFeedback.focus();