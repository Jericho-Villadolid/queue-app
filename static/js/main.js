// Served at /static/js/main.js and linked from templates/base.html.
console.log("BiteLine app loaded");

// Prevent accidental duplicate join submissions.
const joinForm = document.getElementById("join-form");

if (joinForm) {
  const button = joinForm.querySelector("button[type=submit]");

  joinForm.addEventListener("submit", (event) => {
    if (button.disabled) {
      event.preventDefault();
      return;
    }

    button.disabled = true;
    button.textContent = "Getting your ticket…";
  });

  // Restore the button when returning through browser history.
  window.addEventListener("pageshow", () => {
    button.disabled = false;
    button.textContent = "Get a ticket";
  });
}