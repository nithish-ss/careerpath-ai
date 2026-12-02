document.addEventListener("DOMContentLoaded", function () {
  // Mobile navigation toggle
  var toggle = document.getElementById("navToggle");
  var links = document.getElementById("navLinks");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      links.classList.toggle("open");
    });
  }

  // Animate compatibility bars on the landing page
  document.querySelectorAll(".bar-fill").forEach(function (bar) {
    var target = bar.getAttribute("data-width");
    setTimeout(function () { bar.style.width = target + "%"; }, 250);
  });

  // Dismissible alert messages (+ auto hide)
  document.querySelectorAll(".alert").forEach(function (alertBox) {
    var btn = alertBox.querySelector("button");
    if (btn) btn.addEventListener("click", function () { alertBox.remove(); });
    setTimeout(function () { alertBox.remove(); }, 6000);
  });

  // Show / hide password buttons
  document.querySelectorAll(".pw-toggle").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var input = btn.parentElement.querySelector("input");
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
    });
  });

  // Client-side check: password confirmation match on sign up
  var signup = document.getElementById("signupForm");
  if (signup) {
    signup.addEventListener("submit", function (e) {
      var p1 = signup.querySelector("[name=password1]").value;
      var p2 = signup.querySelector("[name=password2]").value;
      if (p1 !== p2) {
        e.preventDefault();
        alert("Passwords do not match. Please re-enter them.");
      }
    });
  }

  // Confirm before deleting the profile
  var del = document.getElementById("deleteForm");
  if (del) {
    del.addEventListener("submit", function (e) {
      if (!confirm("Delete your profile permanently?")) e.preventDefault();
    });
  }

  // Client-side CGPA range hint on the profile form
  var cgpa = document.getElementById("id_cgpa");
  if (cgpa) {
    cgpa.addEventListener("input", function () {
      var v = parseFloat(cgpa.value);
      cgpa.setCustomValidity(v < 0 || v > 10 ? "CGPA must be between 0 and 10" : "");
    });
  }
});

// Lab 7: client-side image checks + live preview (the server validates again)
document.addEventListener("DOMContentLoaded", function () {
  var input = document.getElementById("id_profile_image");
  var form = document.getElementById("imageForm");
  if (!input || !form) return;
  var MAX = 2 * 1024 * 1024;
  var preview = document.getElementById("imagePreview");
  var errBox = document.getElementById("imageClientError");

  function check() {
    var f = input.files && input.files[0];
    errBox.textContent = "";
    preview.hidden = true;
    if (!f) return true;
    if (!/\.(jpe?g|png)$/i.test(f.name) || !/^image\/(jpeg|png)$/.test(f.type)) {
      errBox.textContent = "Only JPG, JPEG and PNG images are allowed.";
      return false;
    }
    if (f.size > MAX) {
      errBox.textContent = "Image is too large (" + (f.size / 1048576).toFixed(1) + " MB). Maximum is 2 MB.";
      return false;
    }
    preview.src = URL.createObjectURL(f);
    preview.hidden = false;
    return true;
  }
  input.addEventListener("change", check);
  form.addEventListener("submit", function (e) {
    if (!check()) e.preventDefault();
  });

  var removeForm = document.getElementById("removeImageForm");
  if (removeForm) {
    removeForm.addEventListener("submit", function (e) {
      if (!confirm("Remove your profile image?")) e.preventDefault();
    });
  }
});
