
document.addEventListener("DOMContentLoaded", () => {
  // Confirm deletion
  document.querySelectorAll("form[data-confirm]").forEach(form => {
    form.addEventListener("submit", event => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll("select[data-autosubmit]").forEach(select => {
    select.addEventListener("change", () => select.form.submit());
  });

  // Update playback time
  document.querySelectorAll("input[data-clock-output]").forEach(input => {
    const output = document.getElementById(input.dataset.clockOutput);
    input.addEventListener("input", () => output.textContent = formatClock(Number(input.value)));
  });

  const nav = document.querySelector("[data-nav]");
  if (nav) {
    const update = () => nav.classList.toggle("scrolled", window.scrollY > 10);
    update();
    window.addEventListener("scroll", update, { passive: true });
  }

  // Scroll content rows
  document.querySelectorAll("[data-scroll]").forEach(button => {
    const track = button.parentElement.querySelector(".row-track");
    button.addEventListener("click", () => {
      track.scrollBy({ left: Number(button.dataset.scroll) * track.clientWidth * 0.9, behavior: "smooth" });
    });
  });
});

function formatClock(totalSeconds) {
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  return hours ? `${hours}:${String(minutes).padStart(2, "0")}:${seconds}` : `${minutes}:${seconds}`;
}
