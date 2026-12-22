/* Scanner page: choose / drop / capture an image, send it to /api/scan, then open the result. */
(() => {
  const $ = (id) => document.getElementById(id);
  const dz = $("dropzone"), file = $("file"), preview = $("preview"), empty = $("dz-empty");
  const analyze = $("analyze"), clearBtn = $("clear"), cam = $("cam"), snap = $("snap");
  const video = $("video"), camBox = $("camera-box"), errBox = $("error"), progress = $("progress");
  let blob = null, stream = null;

  const showError = (msg) => { errBox.textContent = msg; errBox.classList.toggle("on", !!msg); };

  function setImage(b) {
    blob = b; showError("");
    if (!b) { preview.hidden = true; empty.hidden = false; dz.classList.remove("has-img"); analyze.disabled = true; clearBtn.hidden = true; return; }
    preview.src = URL.createObjectURL(b);
    preview.hidden = false; empty.hidden = true; dz.classList.add("has-img");
    analyze.disabled = false; clearBtn.hidden = false;
  }

  function accept(f) {
    if (!f) return;
    if (!f.type.startsWith("image/")) return showError("Please choose an image file.");
    if (f.size > 8 * 1024 * 1024) return showError("That file is larger than 8 MB.");
    stopCamera(); setImage(f);
  }

  dz.addEventListener("click", () => { if (!blob) file.click(); });
  dz.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && !blob) { e.preventDefault(); file.click(); } });
  $("pick").addEventListener("click", () => file.click());
  file.addEventListener("change", () => accept(file.files[0]));
  clearBtn.addEventListener("click", () => { file.value = ""; setImage(null); });
  ["dragenter", "dragover"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", (e) => accept(e.dataTransfer.files[0]));

  // ---- camera ----
  function stopCamera() {
    if (stream) stream.getTracks().forEach((t) => t.stop());
    stream = null; camBox.classList.remove("on"); snap.hidden = true;
  }
  cam.addEventListener("click", async () => {
    if (stream) return stopCamera();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return showError("Camera is not available in this browser. Choose a file instead.");
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      video.srcObject = stream; camBox.classList.add("on"); snap.hidden = false; showError("");
    } catch (e) { showError("Camera access was blocked. Allow camera permission or choose a file instead."); }
  });
  snap.addEventListener("click", () => {
    const c = document.createElement("canvas");
    c.width = video.videoWidth; c.height = video.videoHeight;
    c.getContext("2d").drawImage(video, 0, 0);
    c.toBlob((b) => { stopCamera(); setImage(b); }, "image/jpeg", 0.92);
  });

  // ---- send ----
  analyze.addEventListener("click", async () => {
    if (!blob) return;
    analyze.disabled = true; progress.classList.add("on"); showError("");
    const steps = ["Reading the leaf...", "Running the disease model...", "Measuring affected area..."];
    let i = 0; const timer = setInterval(() => { i = Math.min(i + 1, steps.length - 1); $("progress-text").textContent = steps[i]; }, 1400);
    const form = new FormData();
    form.append("image", blob, blob.name || "capture.jpg");
    try {
      const res = await fetch("/api/scan", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Something went wrong.");
      window.location.href = data.url;
    } catch (e) {
      showError(e.message || "Could not analyze the image. Try another photo.");
      analyze.disabled = false;
    } finally { clearInterval(timer); progress.classList.remove("on"); }
  });
})();
