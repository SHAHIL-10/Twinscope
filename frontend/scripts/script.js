// frontend/script.js
const socket = io("http://localhost:5000");
const file1Input = document.getElementById("file1");
const file2Input = document.getElementById("file2");
const compareBtn = document.getElementById("compareBtn");
const resultDiv = document.getElementById("result");
const progressDiv = document.getElementById("progress");

function fileToBase64(file) {
  return new Promise((res, rej) => {
    const reader = new FileReader();
    reader.onload = () => res(reader.result.split(",")[1]);
    reader.onerror = rej;
    reader.readAsDataURL(file);
  });
}

compareBtn.onclick = async () => {
  // Choose type by extension / or later add dropdown
  const f1 = file1Input.files[0];
  const f2 = file2Input.files[0];
  if (!f1 || !f2) return alert("Select two files");

  // Detect simple types (image/file)
  const isImage = f1.type.startsWith("image") && f2.type.startsWith("image");
  if (isImage) {
    progressDiv.innerText = "Encoding images...";
    const b1 = await fileToBase64(f1);
    const b2 = await fileToBase64(f2);
    socket.emit("compare", { type: "image", file1: b1, file2: b2 });
  } else {
    // send raw text files or base64 for docs
    progressDiv.innerText = "Encoding documents...";
    const b1 = await fileToBase64(f1);
    const b2 = await fileToBase64(f2);
    socket.emit("compare", { type: "document", file1: b1, file2: b2 });
  }
};

socket.on("progress", (p) => {
  progressDiv.innerText = `Progress: ${p.pct || ""}% — ${p.stage || ""}`;
});

socket.on("result", (payload) => {
  progressDiv.innerText = "Completed";
  resultDiv.innerText = JSON.stringify(payload.result, null, 2);
});

socket.on("error", (e) => {
  progressDiv.innerText = "Error: " + (e.message || JSON.stringify(e));
});
