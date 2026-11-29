// Copy buttons: <button class="copy" data-target="element-id">
(function () {
  function fallback(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = document.execCommand("copy");
    area.remove();
    return ok ? Promise.resolve() : Promise.reject(new Error("copy failed"));
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () { return fallback(text); });
    }
    return fallback(text);
  }

  document.querySelectorAll("button.copy").forEach(function (button) {
    button.addEventListener("click", function () {
      var text = document.getElementById(button.dataset.target).textContent.trim();
      copy(text).then(
        function () { flash(button, "Copied", true); },
        function () { flash(button, "Press Ctrl+C", false); }
      );
    });
  });

  function flash(button, label, ok) {
    button.textContent = label;
    button.classList.toggle("done", ok);
    setTimeout(function () {
      button.textContent = "Copy";
      button.classList.remove("done");
    }, 1600);
  }

  // Open the matching accordion when a layer link is followed.
  function openTarget() {
    var el = location.hash && document.getElementById(location.hash.slice(1));
    if (el && el.tagName === "DETAILS") el.open = true;
  }
  window.addEventListener("hashchange", openTarget);
  document.querySelectorAll(".strip a").forEach(function (a) {
    a.addEventListener("click", function () {
      var el = document.getElementById(a.getAttribute("href").slice(1));
      if (el) el.open = true;
    });
  });
  openTarget();
})();
