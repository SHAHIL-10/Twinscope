// backend/server.js
import express from "express";
import http from "http";
import { Server } from "socket.io";
import axios from "axios";
import cors from "cors";
import path from "path";
import { fileURLToPath } from "url";
import puppeteer from "puppeteer";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const server = http.createServer(app);
const io = new Server(server, { cors: { origin: "*" } });

app.use(cors());
app.use(express.json({ limit: "100mb" }));

// serve frontend
app.use(express.static(path.join(__dirname, "../frontend")));

async function screenshotUrlToBase64(url) {
  const browser = await puppeteer.launch({ args: ['--no-sandbox','--disable-setuid-sandbox'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1200, height: 800 });
  await page.goto(url, { waitUntil: "networkidle2", timeout: 30000 });
  const buf = await page.screenshot({ fullPage: false, type: "jpeg", quality: 80 });
  await browser.close();
  return buf.toString("base64");
}

io.on("connection", (socket) => {
  console.log("client connected", socket.id);

  // Single unified compare event
  socket.on("compare", async (payload) => {
    // payload: { type: 'image'|'document'|'website', file1: base64|path|url, file2: ... }
    try {
      socket.emit("progress", { stage: "received", pct: 5 });

      // If website, turn URLs into screenshots (base64)
      if (payload.type === "website") {
        socket.emit("progress", { stage: "screenshotting_site_1", pct: 10 });
        const b64_1 = await screenshotUrlToBase64(payload.file1);
        socket.emit("progress", { stage: "screenshot_site_1_done", pct: 25 });

        socket.emit("progress", { stage: "screenshotting_site_2", pct: 30 });
        const b64_2 = await screenshotUrlToBase64(payload.file2);
        socket.emit("progress", { stage: "screenshot_site_2_done", pct: 45 });

        // replace files with base64 images for analysis
        payload.file1 = b64_1;
        payload.file2 = b64_2;
        // set type to image for python path
        payload.type = "image";
      }

      // At this point payload.file1 and file2 are either:
      // - base64 images (if type===image)
      // - file paths or base64 for docs (if type===document)
      socket.emit("progress", { stage: "forwarding_to_analysis", pct: 50 });

      // POST to Python FastAPI microservice (assumed at localhost:8000)
      const resp = await axios.post("http://localhost:8000/compare", payload, { timeout: 120000 });
      socket.emit("progress", { stage: "analysis_complete", pct: 90 });

      // final result
      socket.emit("result", { status: "completed", result: resp.data });
      socket.emit("progress", { stage: "done", pct: 100 });
    } catch (err) {
      console.error("compare error:", err?.message || err);
      socket.emit("error", { message: err?.message || String(err) });
    }
  });

  socket.on("disconnect", () => {
    console.log("client disconnected", socket.id);
  });
});

const PORT = process.env.PORT || 5000;
server.listen(PORT, () => console.log(`Node server running on http://localhost:${PORT}`));
