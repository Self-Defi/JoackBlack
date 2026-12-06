"use strict";
const byId = (id) => document.getElementById(id);
let config;
let key = "";
let challenge = "";

async function request(url, data) {
  const headers = {};
  if (key) headers.Authorization = "Bearer " + key;
  if (data) headers["Content-Type"] = "application/json";
  const response = await fetch(url, {headers, method: data ? "POST" : "GET",
    body: data ? JSON.stringify(data) : undefined});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Request failed");
  return result;
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function display(parent, data) {
  const list = element("dl");
  for (const [name, value] of Object.entries(data)) {
    list.append(element("dt", name.replaceAll("_", " ")));
    const cell = element("dd");
    if (Array.isArray(value)) {
      for (const item of value) {
        const article = element("article");
        if (item && typeof item === "object") display(article, item);
        else article.textContent = item;
        cell.append(article);
      }
      if (!value.length) cell.textContent = "None";
    } else if (value && typeof value === "object") display(cell, value);
    else cell.textContent = value ?? "";
    list.append(cell);
  }
  parent.append(list);
}

async function refresh(params = "") {
  const result = await request("/api/dashboard" + params);
  const results = byId("results");
  results.replaceChildren();
  display(results, result);
  byId("dashboard").hidden = false;
}

async function updateChallenge() {
  if (config.forms.register) {
    const answer = await request("/api/challenge");
    challenge = answer.token;
    const question = byId("challenge-label");
    if (question) question.textContent = answer.question;
  }
}

function addForm(name, spec) {
  const details = element("details");
  details.open = spec.public;
  details.append(element("summary", spec.label));
  const form = element("form");
  for (const [id, title, type] of spec.fields) {
    const label = element("label");
    const caption = element("span", title);
    if (id === "answer") caption.id = "challenge-label";
    const input = element("input");
    input.name = id;
    input.type = type;
    input.maxLength = 2000;
    if (id === "website") {
      label.hidden = true;
      input.tabIndex = -1;
      input.autocomplete = "off";
    }
    label.append(caption, input);
    form.append(label);
  }
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (name === "call" && Recognition && "processLocally" in Recognition.prototype) {
    const mic = element("button", "Speak request");
    mic.type = "button";
    mic.addEventListener("click", () => {
      const recognition = new Recognition();
      recognition.lang = "en-US";
      recognition.processLocally = true;
      recognition.onresult = (event) => {
        form.elements.utterance.value = event.results[0][0].transcript;
      };
      recognition.onerror = () => { byId("notice").textContent = "Local dictation unavailable. Type your request."; };
      try { recognition.start(); } catch {
        byId("notice").textContent = "Local dictation unavailable. Type your request.";
      }
    });
    form.append(mic);
  }
  form.append(element("button", spec.label));
  const result = element("div");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = {};
    for (const input of form.querySelectorAll("input")) {
      data[input.name] = input.type === "checkbox" ? input.checked :
        input.type === "number" ? (input.value === "" ? null : Number(input.value)) : input.value;
    }
    if (name === "register") data.challenge = challenge;
    try {
      const response = await request("/api/actions/" + name, data);
      result.replaceChildren();
      display(result, response);
      if (name === "call" && response.reply && "speechSynthesis" in window) {
        const voice = element("button", "Play voice reply");
        voice.type = "button";
        voice.addEventListener("click", () => {
          const utterance = new SpeechSynthesisUtterance(response.reply);
          const localVoice = speechSynthesis.getVoices().find((choice) => choice.localService && choice.lang.startsWith("en"));
          if (!localVoice) {
            byId("notice").textContent = "No local speech voice is available.";
            return;
          }
          utterance.voice = localVoice;
          speechSynthesis.cancel();
          speechSynthesis.speak(utterance);
        });
        result.append(voice);
      }
      byId("notice").textContent = "";
      if (key) await refresh();
    } catch (error) {
      byId("notice").textContent = error.message;
    } finally {
      if (name === "register") await updateChallenge().catch(() => {});
    }
  });
  details.append(form, result);
  byId("actions").append(details);
}

async function start() {
  config = await request("/api/config");
  byId("title").textContent = config.title;
  byId("subtitle").textContent = config.subtitle;
  byId("wordmark").hidden = !config.wordmark;
  byId("brand").hidden = config.wordmark;
  byId("brand").textContent = config.name;
  byId("credit").hidden = !config.wordmark;
  document.title = config.title + " | " + config.name;
  if (config.calendar) {
    const calendar = element("a", "Download calendar event");
    calendar.href = "/api/calendar";
    const event = await request("/api/event").catch(() => null);
    if (event) {
      const starts = new Date(event.starts);
      const options = {dateStyle: "medium", timeStyle: "short"};
      byId("public-bar").append(element("p", event.title + " · " + starts.toLocaleString(undefined, options)), calendar);
    } else {
      byId("public-bar").append(element("p", "Registration is closed until an operator configures an event."));
    }
  }
  for (const [name, spec] of Object.entries(config.forms)) {
    if (spec.public) addForm(name, spec);
  }
  const token = new URLSearchParams(location.hash.slice(1)).get("unsubscribe");
  if (token && config.forms.unsubscribe) {
    const form = [...document.forms].find((item) => item.elements.token);
    if (form) form.elements.token.value = token;
    history.replaceState(null, "", location.pathname);
  }
  await updateChallenge();
}
byId("access-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  key = byId("key").value;
  try {
    await refresh();
    byId("access").hidden = true;
    for (const [name, spec] of Object.entries(config.forms)) {
      if (!spec.public) addForm(name, spec);
    }
    byId("key").value = "";
    byId("notice").textContent = "";
  } catch (error) {
    key = "";
    byId("notice").textContent = error.message;
  }
});
byId("filter").addEventListener("submit", (event) => {
  event.preventDefault();
  refresh("?" + new URLSearchParams(new FormData(event.target))).catch((error) => {
    byId("notice").textContent = error.message;
  });
});
start().catch((error) => { byId("notice").textContent = error.message; });
