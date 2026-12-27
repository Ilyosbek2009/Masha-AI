import os
import re
import time
import secrets
import sqlite3
from flask import Flask, request, Response, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # refuse very large requests

PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Masha</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0 auto; max-width: 700px; height: 100vh; height: 100dvh; padding: 12px;
         display: flex; flex-direction: column; font-family: "Segoe UI", sans-serif;
         background: #0f172a; color: #e2e8f0; }
  h1 { display: flex; justify-content: space-between; align-items: center; gap: 16px;
       color: #38bdf8; margin: 4px 0 14px; padding: 0 4px 10px;
       border-bottom: 1px solid #1e293b; font-size: clamp(22px, 7vw, 28px); }
  #box { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
  #box p { margin: 0; padding: 12px 16px; max-width: 85%; border-radius: 18px;
           line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; }
  #box p.You { align-self: flex-end; background: #2563eb; color: white; }
  #box p.AI { align-self: flex-start; background: #1e293b; }
  /* settings slides open and closed */
  #settings { display: flex; gap: 8px; flex-shrink: 0; overflow: hidden;
              max-height: 0; opacity: 0; visibility: hidden; transform: translateY(-10px);
              transition: all 0.35s ease; }
  #settings.open { max-height: 80px; opacity: 1; visibility: visible;
                   transform: none; padding-bottom: 10px; }
  /* messages slide in, and fade out when cleared */
  #box p { animation: appear 0.35s ease; transition: opacity 0.3s, transform 0.3s; }
  #box p.gone { opacity: 0; transform: translateY(12px); }
  @keyframes appear { from { opacity: 0; transform: translateY(12px) scale(0.96); } }
  /* buttons */
  button, input { transition: background 0.2s, border-color 0.2s, transform 0.2s; }
  button:active { transform: scale(0.93); }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
  form { display: flex; gap: 8px; padding-top: 12px; }
  input { flex: 1; min-width: 0; padding: 14px 18px; font-size: 16px; outline: none;
          border: 1px solid #334155; border-radius: 30px; background: #1e293b; color: white; }
  input:focus { border-color: #38bdf8; }
  button { padding: 0 20px; min-height: 44px; border: none; border-radius: 30px;
           background: #38bdf8; color: #0f172a; font-weight: bold; cursor: pointer; }
  button:hover { background: #7dd3fc; }
  #gear { width: 44px; height: 44px; padding: 0; flex-shrink: 0; border-radius: 50%;
          background: #1e293b; font-size: 20px; }
  #gear:hover { background: #334155; }
  #logo { position: fixed; top: 50%; left: 50%; width: min(80vw, 420px); z-index: -1;
          transform: translate(-50%, -50%); opacity: 0.22; pointer-events: none; }
  #logo .ring { transform-origin: 100px 100px; animation: spin 40s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  #pick { width: 52px; padding: 0; flex-shrink: 0; background: #1e293b; font-size: 20px; }
  #box img { display: block; max-width: 100%; max-height: 220px; border-radius: 10px; }
  form button:last-child { flex-shrink: 0; }
  form { gap: 6px; }
  #mic { width: 48px; padding: 0; flex-shrink: 0; background: #1e293b; font-size: 20px; }
  #pick { width: 48px; }
  #mic.on { background: #ef4444; animation: pulse 1s infinite; }
  @keyframes pulse { 50% { transform: scale(1.1); } }
  .tools { display: flex; gap: 10px; }
  #info { width: 44px; height: 44px; padding: 0; border-radius: 50%; background: #1e293b; font-size: 20px; }
  #about { flex-shrink: 0; max-height: 0; overflow: hidden; opacity: 0; visibility: hidden;
           background: #1e293b; border-radius: 16px; padding: 0 16px; line-height: 1.6;
           transition: all 0.35s ease; }
  #about.open { max-height: 40vh; overflow-y: auto; opacity: 1; visibility: visible;
                padding: 12px 16px; margin-bottom: 10px; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; flex-shrink: 0; }
  .chip, #stop, .copy, #voice { background: #1e293b; color: #e2e8f0; font-size: 14px; min-height: 36px; }
  #stop { display: none; align-self: center; background: #ef4444; color: white; padding: 0 20px; }
  .copy { display: block; margin-top: 8px; min-height: 28px; padding: 0 12px; background: #334155; }
  button:disabled { opacity: 0.5; }
  #chips { gap: 12px; margin: 10px 0; }
  #chips + #stop + .row { margin-top: 6px; }
  /* picture waiting to be sent */
  #preview { display: none; position: relative; align-self: flex-start; margin-top: 10px; }
  #preview.show { display: block; }
  #preview img { display: block; width: 76px; height: 76px; object-fit: cover;
                 border-radius: 14px; border: 1px solid #334155; }
  #remove { position: absolute; top: -8px; right: -8px; width: 26px; height: 26px; min-height: 0;
            padding: 0; border-radius: 50%; background: #e2e8f0; color: #0f172a; }
  #settings { flex-wrap: wrap; }
  #settings.open { max-height: 240px; }
  #language { flex: 1; min-height: 44px; padding: 0 12px; font-size: 16px; color: white;
              background: #1e293b; border: 1px solid #334155; border-radius: 22px; }
  #bar { display: flex; gap: 8px; margin-bottom: 8px; }
  #chats { flex: 1; min-width: 0; padding: 0 10px; border-radius: 22px; font-size: 15px;
           background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }
  #new, #theme, #attach { background: #1e293b; color: #e2e8f0; font-size: 14px; }
  #box p .copy { display: inline-block; margin: 8px 6px 0 0; }
  #box p.md { white-space: normal; }
  .md p { margin: 0 0 8px; animation: none !important; padding: 0 !important; background: none !important; max-width: 100% !important; }
  .md ul, .md ol { padding-left: 20px; }
  .md pre { overflow-x: auto; white-space: pre; background: #020617; color: #e2e8f0;
            padding: 10px; border-radius: 10px; }
  .md table { display: block; overflow-x: auto; border-collapse: collapse; }
  .md td, .md th { border: 1px solid #475569; padding: 4px 8px; }
  body.light { background: #f8fafc; color: #0f172a; }
  body.light #box p.AI, body.light input, body.light select, body.light #about,
  body.light #new, body.light #theme, body.light #attach, body.light .chip,
  body.light #voice, body.light #pick, body.light #mic:not(.on), body.light #gear,
  body.light #info, body.light .copy { background: #e2e8f0; color: #0f172a; }
  body.light #logo circle { fill: #f8fafc; }
  /* neater menus and buttons */
  #chats, #language {
    appearance: none; -webkit-appearance: none; cursor: pointer; outline: none;
    height: 44px; min-height: 44px; padding: 0 42px 0 18px; border-radius: 14px;
    text-overflow: ellipsis;
    background-repeat: no-repeat; background-position: right 16px center; background-size: 12px;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%2338bdf8' stroke-width='2'/%3E%3C/svg%3E");
  }
  body.light #chats, body.light #language { background-color: #e2e8f0; }
  #chats option, #language option { background: #1e293b; color: #e2e8f0; }
  #chats:focus, #language:focus { border-color: #38bdf8; }
  #new, #theme, #clear, #voice, #attach, .chip {
    border: 1px solid #334155; border-radius: 14px; white-space: nowrap;
  }
  #new { height: 44px; padding: 0 16px; }
  #new:hover, #theme:hover, #voice:hover, #attach:hover, .chip:hover { border-color: #38bdf8; }
  #new:hover, #theme:hover, #voice:hover, #attach:hover, .chip:hover, .copy:hover {
    filter: brightness(1.15); background: #1e293b;
  }
  body.light #new:hover, body.light #theme:hover, body.light #voice:hover,
  body.light #attach:hover, body.light .chip:hover, body.light .copy:hover { background: #e2e8f0; }
  /* light mode: dark text on light menus */
  body.light #chats, body.light #language, body.light #chats option,
  body.light #language option { background-color: #e2e8f0; color: #0f172a; border-color: #cbd5e1; }
  #rename, #delete { width: 44px; height: 44px; padding: 0; flex-shrink: 0; border-radius: 14px;
                     background: #1e293b; border: 1px solid #334155; }
  #bar { gap: 6px; }
  #rename:hover, #delete:hover { background: #334155; }
  body.light #rename, body.light #delete { background: #e2e8f0; border-color: #cbd5e1; }
  .logout { display: flex; align-items: center; justify-content: center; min-height: 44px;
            padding: 0 16px; border-radius: 14px; text-decoration: none; color: white;
            background: linear-gradient(90deg, #2563eb, #7c3aed); }
</style>
<script src="https://cdn.jsdelivr.net/npm/marked@18.4.1/lib/marked.umd.js"></script>
<script src="https://cdn.jsdelivr.net/npm/dompurify@3.5.1/dist/purify.min.js"></script>
<svg id="logo" viewBox="0 0 200 200" aria-hidden="true">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#38bdf8"/>
      <stop offset="0.5" stop-color="#818cf8"/>
      <stop offset="1" stop-color="#f472b6"/>
    </linearGradient>
  </defs>
  <g class="ring" fill="none" stroke="url(#g)" stroke-width="2">
    <ellipse cx="100" cy="100" rx="92" ry="36"/>
    <ellipse cx="100" cy="100" rx="92" ry="36" transform="rotate(60 100 100)"/>
    <ellipse cx="100" cy="100" rx="92" ry="36" transform="rotate(120 100 100)"/>
  </g>
  <circle cx="100" cy="100" r="50" fill="#0f172a" stroke="url(#g)" stroke-width="4"/>
  <path d="M75 123 V79 L100 106 L125 79 V123" fill="none" stroke="url(#g)"
        stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<h1>Masha
  <span class="tools">
    <button type="button" id="info" aria-label="About the author">ℹ️</button>
    <button type="button" id="gear" aria-label="Settings">⚙️</button>
  </span>
</h1>
<div id="about">
  <!-- write your own information here -->
  <p><b>Author:</b> Ilyos</p>
  <p><b>About:</b> I created Masha, an AI chat assistant, with Python and Flask.</p>
  <p><b>Contact:</b> <a href="https://t.me/Obidjanovv" style = "text-decoration: none; color: #38bdf8;" target="_blank">Telegram</a> and <a href="mailto:ilyosbekobidjonov06@gmail.com" style = "text-decoration: none; color: #38bdf8;" target="_blank">Email</a></p>
</div>
<div id="settings">
  <input id="personality" value="You are friendly and helpful.">
  <select id="language" aria-label="Language">
    <option value="auto">Auto (any language)</option>
    <option value="en-US">English</option>
    <option value="ru-RU">Русский</option>
    <option value="uz-UZ">Oʻzbekcha</option>
  </select>
  <button type="button" id="clear">Clear chat</button>
  <button type="button" id="theme">☀️ Light</button>
  <a href="/logout" class="logout">👤 __USER__ · Log out</a>
</div>
<div id="bar">
  <select id="chats" aria-label="Your chats"></select>
  <button type="button" id="rename" aria-label="Rename chat">✏️</button>
  <button type="button" id="delete" aria-label="Delete chat">🗑️</button>
  <button type="button" id="new">+ New chat</button>
</div>
<div id="box"></div>
<div class="row" id="chips">
  <button type="button" class="chip">Help me study</button>
  <button type="button" class="chip">Tell me a joke</button>
  <button type="button" class="chip">Teach me an English word</button>
</div>
<button type="button" id="stop">■ Stop</button>
<div class="row"><button type="button" id="voice">🔇 Voice replies: off</button>
  <button type="button" id="attach">📎 File</button>
  <input type="file" id="docfile" accept=".pdf,.txt,.md,.csv,.py,.js,.html,.css,.json" hidden></div>
<div id="preview">
  <img id="thumb" alt="Selected picture">
  <button type="button" id="remove" aria-label="Remove picture">✕</button>
</div>
<form id="form">
  <button type="button" id="pick" aria-label="Add image">📷</button>
  <input type="file" id="file" accept="image/*" hidden>
  <button type="button" id="mic" aria-label="Speak">🎤</button>
  <input id="text" placeholder="Type a message" autocomplete="off">
  <button>Send</button>
</form>
<script>
const messages = [];
const $ = (id) => document.getElementById(id);
function show(who, words) {
  const p = document.createElement("p");
  p.className = who;
  p.textContent = (who === "AI" ? "Masha" : who) + ": " + words;
  $("box").appendChild(p);
  p.scrollIntoView();
  return p;
}
$("info").onclick = () => $("about").classList.toggle("open");
$("gear").onclick = () => $("settings").classList.toggle("open");
$("clear").onclick = () => {
  controller?.abort();
  window.speechSynthesis?.cancel();
  messages.length = 0;
  save();
  $("chips").style.display = "flex";
  const old = [...$("box").children];
  old.forEach((p) => p.classList.add("gone"));
  setTimeout(() => old.forEach((p) => p.remove()), 300);
};
// choose a picture and make it smaller
let image = null;
$("pick").onclick = () => $("file").click();
$("file").onchange = () => {
  const file = $("file").files[0];
  if (!file) return;
  const img = new Image();
  img.onload = () => {
    const scale = Math.min(1, 512 / Math.max(img.width, img.height));
    const canvas = document.createElement("canvas");
    canvas.width = img.width * scale;
    canvas.height = img.height * scale;
    canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
    image = canvas.toDataURL("image/jpeg", 0.8);
    $("thumb").src = image;
    $("preview").classList.add("show");
    URL.revokeObjectURL(img.src);
  };
  img.src = URL.createObjectURL(file);
};
function clearPicture() {
  image = null;
  $("file").value = "";
  $("preview").classList.remove("show");
}
$("remove").onclick = clearPicture;
// speak instead of typing (Chrome or Edge)
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
let listener = null;
$("mic").onclick = () => {
  if (!Speech) { alert("Voice input does not work in this browser. Try Chrome."); return; }
  if (listener) { listener.stop(); return; }
  listener = new Speech();
  listener.lang = $("language").value === "auto" ? navigator.language : $("language").value;
  listener.interimResults = true;
  listener.onresult = (e) => {
    $("text").value = [...e.results].map((r) => r[0].transcript).join("");
  };
  listener.onerror = (e) => alert("Microphone error: " + e.error);
  listener.onend = () => { $("mic").classList.remove("on"); listener = null; };
  listener.start();
  $("mic").classList.add("on");
};
// chats, saved in this browser
let controller = null;
let chats = [], current = null;
const STORE = "chats:__USER__";
try { chats = JSON.parse(localStorage.getItem(STORE)) || []; } catch (err) {}
if (!chats.length) chats = [{id: Date.now(), messages: []}];

function save() {
  current.messages = messages.map(({picture, ...m}) => m);  // pictures are not saved
  try { localStorage.setItem(STORE, JSON.stringify(chats)); } catch (err) {}
  listChats();
}
function listChats() {
  $("chats").replaceChildren(...chats.map((c) => {
    const first = c.messages[0];
    const title = c.name || (first ? (first.shown || first.content).slice(0, 30) : "New chat");
    return new Option(title, c.id, false, c === current);
  }));
}
function format(p, text) {
  if (window.marked && window.DOMPurify) {
    p.classList.add("md");
    p.innerHTML = DOMPurify.sanitize(marked.parse(text), {FORBID_TAGS: ["img", "style", "form"]});
  } else {
    p.textContent = "Masha: " + text;
  }
}
function addButton(p, label, action) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.textContent = label;
  button.onclick = () => action(button);
  p.appendChild(button);
}
function render() {
  $("box").innerHTML = "";
  const lastUser = messages.map((m) => m.role).lastIndexOf("user");
  messages.forEach((m, i) => {
    if (m.role === "user") {
      const p = show("You", m.shown || m.content);
      if (m.picture) {
        const img = document.createElement("img");
        img.src = m.picture;
        p.prepend(img);
      }
      if (i === lastUser && !controller) addButton(p, "Edit", () => {
        if (controller) return;
        image = m.picture || null;
        if (image) { $("thumb").src = image; $("preview").classList.add("show"); }
        $("text").value = m.shown || m.content;
        messages.splice(i);
        save();
        render();
        $("text").focus();
      });
    } else {
      const p = show("AI", "");
      format(p, m.content);
      addButton(p, "Copy", async (b) => {
        try { await navigator.clipboard.writeText(m.content); b.textContent = "Copied ✓"; }
        catch (err) { b.textContent = "Could not copy"; }
      });
      if (i === messages.length - 1) addButton(p, "Regenerate", () => {
        if (controller) return;
        messages.pop();
        render();
        ask();
      });
    }
  });
  $("chips").style.display = messages.length ? "none" : "flex";
  $("box").scrollTop = $("box").scrollHeight;
}
function openChat(chat) {
  controller?.abort();
  controller = null;
  window.speechSynthesis?.cancel();
  $("stop").style.display = "none";
  current = chat;
  messages.length = 0;
  messages.push(...chat.messages);
  listChats();
  render();
}
$("chats").onchange = () => openChat(chats.find((c) => c.id == $("chats").value));
$("new").onclick = () => {
  let chat = chats.find((c) => !c.messages.length);
  if (!chat) chats.unshift(chat = {id: Date.now(), messages: []});
  openChat(chat);
};

$("rename").onclick = () => {
  const name = prompt("New name for this chat:", current.name || "");
  if (name === null) return;  // Cancel was pressed
  current.name = name.trim().slice(0, 40);
  save();
};
$("delete").onclick = () => {
  if (!confirm("Delete this chat?")) return;
  chats = chats.filter((c) => c !== current);
  if (!chats.length) chats = [{id: Date.now(), messages: []}];
  openChat(chats[0]);
  save();
};

// light theme
function setTheme(light) {
  document.body.classList.toggle("light", light);
  $("theme").textContent = light ? "🌙 Dark" : "☀️ Light";
}
try { setTheme(localStorage.getItem("theme") === "light"); } catch (err) {}
$("theme").onclick = () => {
  const light = !document.body.classList.contains("light");
  setTheme(light);
  try { localStorage.setItem("theme", light ? "light" : "dark"); } catch (err) {}
};

// read a text file or PDF
let doc = null;
$("attach").onclick = () => {
  if (doc) { doc = null; $("attach").textContent = "📎 File"; return; }
  $("docfile").click();
};
$("docfile").onchange = async () => {
  const file = $("docfile").files[0];
  if (!file) return;
  $("attach").textContent = "Reading...";
  try {
    let text = "";
    if (file.name.toLowerCase().endsWith(".pdf")) {
      const base = "https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/build/";
      const pdfjs = await import(base + "pdf.min.mjs");
      pdfjs.GlobalWorkerOptions.workerSrc = base + "pdf.worker.min.mjs";
      const pdf = await pdfjs.getDocument({data: await file.arrayBuffer()}).promise;
      for (let n = 1; n <= pdf.numPages && text.length < 6000; n++) {
        const content = await (await pdf.getPage(n)).getTextContent();
        text += content.items.map((item) => item.str).join(" ") + "\\n";
      }
    } else {
      text = await file.text();
    }
    if (!text.trim()) throw new Error("No text found (a scanned PDF?)");
    doc = {name: file.name, text: text.slice(0, 6000)};
    $("attach").textContent = "📎 " + file.name.slice(0, 15) + " ✕";
  } catch (err) {
    alert("Could not read the file: " + err.message);
    $("attach").textContent = "📎 File";
  }
  $("docfile").value = "";
};

// remember the chosen language
try { $("language").value = localStorage.getItem("language") || "auto"; } catch (err) {}
$("language").onchange = () => {
  try { localStorage.setItem("language", $("language").value); } catch (err) {}
};

// spoken replies
let speak = false;
$("voice").onclick = () => {
  speak = !speak;
  $("voice").textContent = speak ? "🔊 Voice replies: on" : "🔇 Voice replies: off";
  if (!speak) window.speechSynthesis?.cancel();
};

// suggestion buttons
document.querySelectorAll(".chip").forEach((chip) => {
  chip.onclick = () => {
    $("text").value = chip.textContent;
    $("form").requestSubmit();
  };
});
$("stop").onclick = () => controller?.abort();

async function ask() {
  const question = messages[messages.length - 1];
  const mine = new AbortController();
  controller = mine;
  $("stop").style.display = "block";
  const waiting = show("AI", "thinking...");
  let reply = "", problem = "";
  try {
    const res = await fetch("/chat", {
      method: "POST",
      signal: mine.signal,
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        messages: messages.slice(-20).map(({role, content}) => ({role, content})),
        image: question.picture, personality: $("personality").value,
        language: $("language").value})
    });
    if (!res.ok) throw new Error(res.status === 429
      ? "Too many messages. Wait a minute." : "Server error. Check the terminal.");
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      reply += decoder.decode(value, {stream: true});
      format(waiting, reply);
      $("box").scrollTop = $("box").scrollHeight;
    }
    if (speak && window.speechSynthesis) {
      const voice = new SpeechSynthesisUtterance(reply);
      if ($("language").value !== "auto") voice.lang = $("language").value;
      speechSynthesis.speak(voice);
    }
  } catch (err) {
    if (err.name !== "AbortError") problem = err.message;
  }
  if (controller !== mine) return;  // another chat was opened
  controller = null;
  $("stop").style.display = "none";
  if (!messages.includes(question)) return;  // the chat was cleared
  if (reply) messages.push({role: "assistant", content: reply});
  save();
  render();
  // no answer: keep the question, so that Edit can send it again
  if (!reply) show("AI", problem || "Stopped.");
}

$("form").onsubmit = (e) => {
  e.preventDefault();
  if (controller) return;  // wait for the current answer
  if (listener) { listener.onresult = null; listener.stop(); }
  if (!$("text").value.trim() && !image && !doc) return;
  const words = $("text").value.trim() || (image ? "Describe this image." : "Summarize this file.");
  $("text").value = "";
  window.speechSynthesis?.cancel();
  const question = {role: "user", content: words};
  if (doc) {
    question.shown = words + " (📎 " + doc.name + ")";
    question.content = words + "\\n\\nFile " + doc.name + ":\\n" + doc.text;
    doc = null;
    $("attach").textContent = "📎 File";
  }
  if (image) { question.picture = image; clearPicture(); }
  messages.push(question);
  save();
  render();
  ask();
};

openChat(chats[0]);
</script>
"""

# ---------- accounts ----------
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = bool(os.environ.get("RENDER"))  # HTTPS only on Render
DATABASE_URL = os.environ.get("DATABASE_URL")  # online database for hosting


def db(sql, values=()):
    """Run one SQL command and return the first row, if there is one."""
    if DATABASE_URL:
        import psycopg
        connection = psycopg.connect(DATABASE_URL)
        sql = sql.replace("?", "%s")
    else:
        connection = sqlite3.connect("users.db")  # a file on your laptop
    try:
        cursor = connection.cursor()
        cursor.execute(sql, values)
        row = cursor.fetchone() if cursor.description else None
        connection.commit()
        return row
    finally:
        connection.close()


db("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, password TEXT NOT NULL)")

LOGIN = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Masha - sign in</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 16px;
         font-family: "Segoe UI", sans-serif; background: #0f172a; color: #e2e8f0; }
  form { width: 100%; max-width: 340px; display: flex; flex-direction: column; gap: 12px;
         background: #1e293b; padding: 24px; border-radius: 20px; }
  h1 { margin: 0; text-align: center; color: #38bdf8; }
  input, button { padding: 13px 16px; font-size: 16px; border-radius: 14px; border: 1px solid #334155; }
  input { background: #0f172a; color: white; }
  button { background: #38bdf8; color: #0f172a; font-weight: bold; cursor: pointer; }
  button.second { background: none; color: #38bdf8; }
  p { margin: 0; text-align: center; color: #fca5a5; }
  body { overflow: hidden; }
  body::before, body::after { content: ""; position: fixed; width: 320px; height: 320px;
    border-radius: 50%; filter: blur(90px); opacity: 0.45; z-index: -1; animation: drift 9s ease-in-out infinite alternate; }
  body::before { background: #38bdf8; top: -80px; left: -80px; }
  body::after { background: #f472b6; bottom: -80px; right: -80px; animation-delay: -4s; }
  @keyframes drift { to { transform: translate(40px, 30px); } }
  form { background: rgba(30, 41, 59, 0.75); backdrop-filter: blur(16px); border: 1px solid #334155;
         border-radius: 28px; padding: 32px 24px; box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
         animation: appear 0.5s ease; }
  @keyframes appear { from { opacity: 0; transform: translateY(20px); } }
  .avatar { width: 72px; height: 72px; margin: 0 auto; display: grid; place-items: center;
            border-radius: 50%; font-size: 36px; font-weight: bold; color: white;
            background: linear-gradient(135deg, #38bdf8, #818cf8, #f472b6); }
  .hint { color: #94a3b8; font-size: 14px; }
  p:empty { display: none; }
  input { outline: none; transition: border-color 0.2s, box-shadow 0.2s; }
  input:focus { border-color: #38bdf8; box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.25); }
  button { transition: transform 0.2s, filter 0.2s; }
  button:hover { filter: brightness(1.12); }
  button:active { transform: scale(0.97); }
  button[value="login"] { border: none; background: linear-gradient(90deg, #38bdf8, #818cf8); }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; } }
</style>
<form method="post">
  <div class="avatar">M</div>
  <h1>Masha</h1>
  <p class="hint">Log in or create an account to chat</p>
  <p>__MESSAGE__</p>
  <input name="name" placeholder="Username" autocomplete="username" required>
  <input name="password" type="password" placeholder="Password (8+ characters)"
         autocomplete="current-password" required>
  <button name="action" value="login">Log in</button>
  <button name="action" value="register" class="second">Create account</button>
  <a href="/guest" class="hint" style="text-align:center">Continue as guest</a>
</form>
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""
    if request.method == "POST":
        name = request.form["name"].strip().lower()
        password = request.form["password"]
        if too_many():
            message = "Too many tries. Wait a minute."
        elif not re.fullmatch(r"[a-z0-9_]{3,20}", name):
            message = "Username: 3-20 letters (a-z), numbers or _"
        else:
            row = db("SELECT password FROM users WHERE name = ?", (name,))
            if request.form["action"] == "register":
                if row:
                    message = "That username is taken."
                elif len(password) < 8:
                    message = "Use at least 8 characters."
                else:
                    db("INSERT INTO users (name, password) VALUES (?, ?)",
                       (name, generate_password_hash(password)))
                    session["user"] = name
                    return redirect("/")
            elif row and check_password_hash(row[0], password):
                session["user"] = name
                return redirect("/")
            else:
                message = "Wrong username or password."
    return LOGIN.replace("__MESSAGE__", message)


@app.route("/guest")
def guest():
    session.clear()
    session["guest"] = True  # chat without an account
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def home():
    if "user" in session:
        return PAGE.replace("__USER__", session["user"])
    if "guest" in session:
        # "!" is not allowed in usernames, so no account can share this name
        return (PAGE.replace("👤 __USER__ · Log out", "👤 Guest · Log in")
                .replace("__USER__", "guest!"))
    return redirect("/login")

LIMIT = 10  # messages per minute for each visitor
recent = {}


def too_many():
    # X-Forwarded-For is not used: visitors can fake it
    visitor = request.headers.get("CF-Connecting-IP") or request.remote_addr
    now = time.time()
    times = [t for t in recent.get(visitor, []) if now - t < 60]
    if len(times) >= LIMIT:
        return True
    recent[visitor] = times + [now]
    return False


def valid(data):
    """Accept only the kind of data that our own page sends."""
    if not isinstance(data, dict) or not isinstance(data.get("personality", ""), str):
        return False
    messages, image = data.get("messages"), data.get("image")
    if not isinstance(messages, list) or not messages:
        return False
    for m in messages:
        if not (isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str) and len(m["content"]) <= 8000):
            return False
    # a picture must be the picture itself, never a web address
    return image is None or (isinstance(image, str)
                             and image.startswith("data:image/jpeg;base64,"))


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"  # other sites cannot frame yours
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.route("/chat", methods=["POST"])
def answer():
    if "user" not in session and "guest" not in session:
        return "Please log in", 401
    if too_many():
        return "Too many messages", 429
    data = request.get_json(silent=True)
    if not valid(data):
        return "Bad request", 400
    languages = {"en-US": "English", "ru-RU": "Russian", "uz-UZ": "Uzbek (Latin script)"}
    language = languages.get(data.get("language"),
                             "the same language as the user's last message")
    system = ("Your name is Masha. " + data.get("personality", "")[:300]
              + f" Always answer in {language}.")
    # keep only what we expect, so nobody can add their own system message
    messages = [{"role": "system", "content": system}] + [
        {"role": m["role"], "content": m["content"]} for m in data["messages"][-20:]]
    image = data.get("image")
    return Response(write_answer(messages, image), mimetype="text/plain",
                    headers={"Cache-Control": "no-cache, no-transform",
                             "X-Accel-Buffering": "no"})

def write_answer(messages, image):
    """Send the answer piece by piece, as the model writes it."""
    empty = True
    try:
        key = os.environ.get("GROQ_API_KEY")
        if key:  # hosted on Render: use Groq
            from groq import Groq
            client = Groq(api_key=key)
            if image:  # this model can see pictures
                messages[-1]["content"] = [
                    {"type": "text", "text": messages[-1]["content"]},
                    {"type": "image_url", "image_url": {"url": image}}]
                response = client.chat.completions.create(
                    model="qwen/qwen3.8-27b", messages=messages)
                text = response.choices[0].message.content
                yield re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
                return
            for part in client.chat.completions.create(
                    model="openai/gpt-oss-120b", messages=messages, stream=True):
                piece = part.choices[0].delta.content if part.choices else None
                if piece:
                    empty = False
                    yield piece
        else:  # on your laptop: use Ollama
            from ollama import chat
            model = "llama3.2:1b"
            if image:
                model = "moondream"  # this model can see pictures
                # send only this question and picture: no history
                messages = [{"role": "user", "content": messages[-1]["content"],
                             "images": [image.split(",", 1)[1]]}]
            for part in chat(model=model, messages=messages, stream=True,
                             keep_alive="30m", options={"num_predict": 300}):
                piece = part["message"]["content"]
                if piece:
                    empty = False
                    yield piece
        if empty:
            yield "I got no answer. Please try again."
    except Exception as error:  # show the problem on the page
        print(error)
        yield "Something went wrong. Please try again."  # details stay in the terminal

if __name__ == "__main__":
    app.run(port=5000)