const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Fade elements in as they scroll into view, staggering neighbours.
const observer = new IntersectionObserver(
  (entries) => {
    entries
      .filter((entry) => entry.isIntersecting)
      .forEach((entry, index) => {
        if (!entry.target.style.getPropertyValue("--i")) {
          entry.target.style.setProperty("--i", index % 8);
        }
        entry.target.classList.add("in");
        observer.unobserve(entry.target);
      });
  },
  { threshold: 0.05 }
);
document.querySelectorAll(".reveal").forEach((element) => observer.observe(element));

// Count numbers up from zero.
document.querySelectorAll("[data-count]").forEach((element) => {
  const target = Number(element.dataset.count);
  if (calm || !target) return;
  const start = performance.now();
  const step = (now) => {
    const progress = Math.min((now - start) / 1200, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    element.textContent = Math.round(target * eased).toLocaleString("en-IN");
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
});

// Product strip arrows and progress bar.
const strip = document.getElementById("strip");
if (strip) {
  const bar = document.querySelector("#strip-progress i");
  const update = () => {
    const visible = strip.clientWidth / strip.scrollWidth;
    const travel = strip.scrollWidth - strip.clientWidth;
    bar.style.width = `${visible * 100}%`;
    bar.style.marginLeft = `${travel ? (strip.scrollLeft / travel) * (1 - visible) * 100 : 0}%`;
  };
  document.querySelectorAll("[data-scroll]").forEach((button) =>
    button.addEventListener("click", () =>
      strip.scrollBy({ left: Number(button.dataset.scroll) * strip.clientWidth * 0.8, behavior: "smooth" })
    )
  );
  strip.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
}

// Ask before clearing history.
document.querySelectorAll("form[data-confirm]").forEach((form) =>
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  })
);

// Drifting dots that link up when close, behind the dashboard and Photo Match.
const canvas = document.getElementById("particles");
if (canvas) {
  const context = canvas.getContext("2d");
  let dots = [];

  const resize = () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const count = Math.min(Math.round((canvas.width * canvas.height) / 16000), 90);
    dots = Array.from({ length: count }, () => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      vx: (Math.random() - 0.5) * 0.45,
      vy: (Math.random() - 0.5) * 0.45,
      r: Math.random() * 1.8 + 0.8,
    }));
  };

  const paint = () => {
    context.clearRect(0, 0, canvas.width, canvas.height);
    dots.forEach((dot, i) => {
      dot.x = (dot.x + dot.vx + canvas.width) % canvas.width;
      dot.y = (dot.y + dot.vy + canvas.height) % canvas.height;
      context.fillStyle = "rgba(240, 196, 227, .75)";
      context.beginPath();
      context.arc(dot.x, dot.y, dot.r, 0, Math.PI * 2);
      context.fill();
      for (let j = i + 1; j < dots.length; j++) {
        const distance = Math.hypot(dot.x - dots[j].x, dot.y - dots[j].y);
        if (distance < 120) {
          context.strokeStyle = `rgba(215, 156, 198, ${0.28 * (1 - distance / 120)})`;
          context.beginPath();
          context.moveTo(dot.x, dot.y);
          context.lineTo(dots[j].x, dots[j].y);
          context.stroke();
        }
      }
    });
    if (!calm) requestAnimationFrame(paint);
  };

  window.addEventListener("resize", () => {
    resize();
    if (calm) paint();
  });
  resize();
  paint();
}

// Type example searches into the empty search box.
const searchInput = document.getElementById("search-input");
if (searchInput && !calm) {
  const examples = ["white sneakers under your budget", "a saree for a wedding", "an oversized t-shirt", "black jeans"];
  let example = 0;
  let length = 0;
  let step = 1;
  const type = () => {
    length += step;
    searchInput.placeholder = `Search for ${examples[example].slice(0, length)}`;
    let wait = step > 0 ? 75 : 35;
    if (length === examples[example].length) {
      step = -1;
      wait = 1600;
    } else if (length === 0) {
      step = 1;
      example = (example + 1) % examples.length;
    }
    setTimeout(type, wait);
  };
  type();
}

// Home page hero: roll to the next picture every few seconds, pausing on hover.
const slides = document.querySelectorAll(".roller-item");
if (slides.length > 1 && !calm) {
  const roller = slides[0].parentElement;
  let current = 0;
  setInterval(() => {
    if (document.hidden || roller.matches(":hover, :focus-within")) return;
    const leaving = slides[current];
    current = (current + 1) % slides.length;
    slides.forEach((slide) => slide.classList.remove("off"));
    leaving.classList.replace("on", "off");
    slides[current].classList.add("on");
  }, 2800);
}
