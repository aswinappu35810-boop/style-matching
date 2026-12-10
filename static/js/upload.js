const form = document.getElementById("match-form");

if (form) {
  const input = document.getElementById("id_image");
  const zone = document.getElementById("drop-zone");
  const preview = document.getElementById("preview");
  const dropText = document.getElementById("drop-text");
  const button = document.getElementById("submit");
  const loader = document.getElementById("loader");
  const loaderText = document.getElementById("loader-text");
  const budget = document.getElementById("id_budget");
  const slider = document.getElementById("budget-range");
  let timer;

  function showPreview() {
    const file = input.files[0];
    if (!file) return;
    URL.revokeObjectURL(preview.src);
    preview.src = URL.createObjectURL(file);
    preview.classList.remove("hidden");
    dropText.classList.add("hidden");
    zone.classList.add("has-photo");
  }

  input.addEventListener("change", showPreview);

  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("dragging");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragging"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("dragging");
    if (event.dataTransfer.files.length) {
      input.files = event.dataTransfer.files;
      showPreview();
    }
  });

  // Keep the budget box and slider in step.
  slider.addEventListener("input", () => (budget.value = slider.value));
  budget.addEventListener("input", () => (slider.value = budget.value));

  form.addEventListener("submit", () => {
    button.disabled = true;
    loader.hidden = false;
    const steps = ["Reading your photo…", "Finding matching pieces…", "Styling your outfits…"];
    let step = 0;
    timer = setInterval(() => {
      step = Math.min(step + 1, steps.length - 1);
      loaderText.textContent = steps[step];
    }, 5000);
  });

  // Coming back with the browser's Back button must not leave the loader up.
  window.addEventListener("pageshow", () => {
    clearInterval(timer);
    button.disabled = false;
    loader.hidden = true;
  });
}
