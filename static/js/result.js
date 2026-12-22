/* Result page: the slider blends the lesion overlay over the original photo. */
(() => {
  const range = document.getElementById("blend"), top = document.getElementById("overlay-img"), out = document.getElementById("blend-out");
  if (!range) return;
  const apply = () => { top.style.opacity = range.value / 100; out.textContent = range.value + "%"; };
  range.addEventListener("input", apply); apply();
})();
