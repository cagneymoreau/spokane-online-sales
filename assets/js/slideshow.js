// Moves on by itself every few seconds. Stops while someone is on it, for good once they press Pause or move it themselves,
// and never starts by itself for people whose device asks for less motion.
document.querySelectorAll(".slideshow").forEach(function (show) {
  var track = show.querySelector(".slides");
  var slides = track.querySelectorAll("img");
  var play = show.querySelector("[data-play]");
  var count = show.querySelector(".slide-count");
  var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var playing = !calm;
  var over = false;

  function step() { return slides[1].offsetLeft - slides[0].offsetLeft; }
  function atEnd() { return track.scrollLeft + track.clientWidth >= track.scrollWidth - 4; }
  function at() { return atEnd() ? slides.length - 1 : Math.round(track.scrollLeft / step()); }

  function go(by) {
    var left;
    if (by > 0 && atEnd()) left = 0;
    else if (by < 0 && track.scrollLeft < 4) left = track.scrollWidth;
    else left = (Math.round(track.scrollLeft / step()) + by) * step();
    track.scrollTo({ left: left, behavior: calm ? "auto" : "smooth" });
  }
  function setPlaying(on) {
    playing = on;
    play.textContent = on ? "Pause" : "Play";
    play.setAttribute("aria-label", (on ? "Pause" : "Play") + " the slideshow");
  }
  function label() { count.textContent = at() + 1 + " / " + slides.length; }

  show.querySelectorAll("[data-go]").forEach(function (b) {
    b.addEventListener("click", function () { setPlaying(false); go(Number(b.dataset.go)); });
  });
  play.addEventListener("click", function () { setPlaying(!playing); });
  track.addEventListener("touchstart", function () { setPlaying(false); }, { passive: true });
  track.addEventListener("wheel", function (e) { if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) setPlaying(false); }, { passive: true });
  track.addEventListener("keydown", function (e) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault(); setPlaying(false); go(e.key === "ArrowRight" ? 1 : -1);
  });
  track.addEventListener("mouseenter", function () { over = true; });
  track.addEventListener("mouseleave", function () { over = false; });
  track.addEventListener("scroll", label, { passive: true });

  show.querySelector(".slide-controls").hidden = false;
  setPlaying(playing);
  label();
  setInterval(function () { if (playing && !over && !document.hidden) go(1); }, 4000);
});
