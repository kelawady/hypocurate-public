// "Re-run the test" (Stage B merge 1; owner, 2026-11-29): while the re-run works, the button says so and cannot be
// clicked again. The server answers with the Result page, whose address ends in #rerun-result, so the browser brings
// the result box into view by itself.
(function () {
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form.classList || !form.classList.contains("rerun-form")) { return; }
    var button = form.querySelector("button[type=submit]");
    if (!button) { return; }
    if (button.disabled) { event.preventDefault(); return; }
    // disabled after the submit is under way, so the form still sends
    window.setTimeout(function () {
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      button.textContent = button.getAttribute("data-working") || "Working…";
    }, 0);
  });
})();
