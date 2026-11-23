(function () {
  "use strict";

  // Read API_URL from config.js. If config.js is missing, fall back to an
  // empty string so the page can show a helpful message instead of crashing.
  const apiBase =
    typeof API_URL !== "undefined" ? String(API_URL).trim().replace(/\/+$/, "") : "";

  const form = document.getElementById("note-form");
  const textarea = document.getElementById("note-text");
  const addButton = document.getElementById("add-button");
  const messageEl = document.getElementById("message");
  const listEl = document.getElementById("notes-list");
  const emptyEl = document.getElementById("notes-empty");
  const countEl = document.getElementById("notes-count");
  const charCountEl = document.getElementById("char-count");

  const MAX_LENGTH = 2000;
  let notes = [];
  let messageTimer = null;

  function apiUrl(path) {
    return apiBase + path;
  }

  function setMessage(text, type) {
    window.clearTimeout(messageTimer);
    messageEl.textContent = text || "";
    messageEl.className = "message" + (type ? " message--" + type : "");

    if (text && type === "success") {
      messageTimer = window.setTimeout(function () {
        messageEl.textContent = "";
        messageEl.className = "message";
      }, 3000);
    }
  }

  function formatDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
      return "";
    }
    return date.toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  }

  function updateCharCount() {
    charCountEl.textContent = textarea.value.length + " / " + MAX_LENGTH;
  }

  function updateCount() {
    countEl.textContent = String(notes.length);
    emptyEl.hidden = notes.length > 0;
  }

  function renderNotes() {
    listEl.textContent = "";
    const fragment = document.createDocumentFragment();

    notes.forEach(function (note) {
      const item = document.createElement("li");
      item.className = "note";

      const text = document.createElement("p");
      text.className = "note__text";
      text.textContent = note.text || "";

      const footer = document.createElement("div");
      footer.className = "note__footer";

      const time = document.createElement("time");
      time.className = "note__time";
      time.dateTime = note.created || "";
      time.textContent = formatDate(note.created);

      const remove = document.createElement("button");
      remove.className = "button button--danger";
      remove.type = "button";
      remove.textContent = "Delete";
      remove.setAttribute("aria-label", "Delete note");
      remove.addEventListener("click", function () {
        deleteNote(note.id, remove);
      });

      footer.appendChild(time);
      footer.appendChild(remove);
      item.appendChild(text);
      item.appendChild(footer);
      fragment.appendChild(item);
    });

    listEl.appendChild(fragment);
    updateCount();
  }

  async function loadNotes() {
    if (!apiBase) {
      setMessage(
        "API URL is not set. Open frontend/config.js and paste your API Gateway URL.",
        "error"
      );
      renderNotes();
      return;
    }

    setMessage("Loading notes...", "");

    try {
      const response = await fetch(apiUrl("/notes"), {
        headers: { Accept: "application/json" },
      });

      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }

      const data = await response.json();
      notes = Array.isArray(data)
        ? data
        : data && Array.isArray(data.notes)
        ? data.notes
        : [];

      notes.sort(function (a, b) {
        return String(b.created || "").localeCompare(String(a.created || ""));
      });

      renderNotes();
      setMessage("", "");
    } catch (error) {
      console.error("Could not load notes:", error);
      notes = [];
      renderNotes();
      setMessage(
        "Could not load notes. The API may be unreachable. Check your connection and API URL.",
        "error"
      );
    }
  }

  async function addNote(text) {
    const response = await fetch(apiUrl("/notes"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ text: text }),
    });

    if (!response.ok) {
      throw new Error("HTTP " + response.status);
    }

    return response.json();
  }

  async function deleteNote(id, button) {
    if (!id) {
      return;
    }

    button.disabled = true;

    try {
      const response = await fetch(apiUrl("/notes/" + encodeURIComponent(id)), {
        method: "DELETE",
        headers: { Accept: "application/json" },
      });

      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }

      notes = notes.filter(function (note) {
        return note.id !== id;
      });

      renderNotes();
      setMessage("Note deleted.", "success");
    } catch (error) {
      console.error("Could not delete note:", error);
      button.disabled = false;
      setMessage("Could not delete the note. Please try again.", "error");
    }
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const text = textarea.value.trim();

    if (!apiBase) {
      setMessage(
        "API URL is not set. Open frontend/config.js and paste your API Gateway URL.",
        "error"
      );
      return;
    }

    if (!text) {
      setMessage("Write something before adding a note.", "error");
      textarea.focus();
      return;
    }

    addButton.disabled = true;
    addButton.textContent = "Adding...";

    try {
      const created = await addNote(text);

      if (created && created.id) {
        notes.unshift(created);
      } else {
        notes.unshift({
          id: "",
          text: text,
          created: new Date().toISOString(),
        });
      }

      renderNotes();
      textarea.value = "";
      updateCharCount();
      setMessage("Note added.", "success");
    } catch (error) {
      console.error("Could not add note:", error);
      setMessage("Could not save the note. Please try again.", "error");
    } finally {
      addButton.disabled = false;
      addButton.textContent = "Add note";
    }
  });

  textarea.addEventListener("input", updateCharCount);

  updateCharCount();
  loadNotes();
})();
