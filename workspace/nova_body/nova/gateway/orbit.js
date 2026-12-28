// @nova: Follow the local team, send scoped requests and show live replies, activity and reviewed source on a phone.
"use strict";
const $ = (id) => document.getElementById(id);
const nav = document.querySelector("nav"),
  pages = ["nova", "workshop", "activity", "files"];
const names = { cole: "You", codex: "Codex", claude: "Claude", nova: "Nova" };
const errors = {
  bad_image: "Choose another photo or screenshot.",
  refresh:
    "The available actions changed. Check the conversation before sending again.",
  missing: "This action is unavailable right now.",
  offline: "The PC is offline. Reconnecting…",
  expired: "The code expired or ran out of tries. Generate another on your PC.",
  invalid_code: "Incorrect code. Check the eight digits.",
  invalid: "Check your message and try again.",
  uncertain: "Delivery is uncertain. Check the feed before sending again.",
  conversation_changed:
    "The desktop changed conversations. Your message was not sent. Check the current chat first.",
  update_controller:
    "Update and restart NovaChat on your PC to use phone chat.",
  wrong_controller: "The controller belongs to another workspace.",
  busy: "Nova is busy. Please try again shortly.",
  already_sent: "Already submitted. Check the result before sending again.",
  slow_down: "Too many requests. Wait a moment.",
  files_unavailable: "Source is unavailable. Check the PC.",
  unavailable: "This service is temporarily unavailable.",
  not_pending: "This turn has already ended.",
  nova_off: "Start Nova to chat.",
};
let view = "nova",
  linked = false,
  current = null,
  thread = "",
  pending = "",
  sending = false,
  pollBusy = false,
  cursor = 0,
  first = 0,
  seen = null,
  entries = [],
  files = [],
  limit = 40,
  preview = "",
  sourceRev = "",
  lastTurns = "",
  lastPosts = "",
  previous = {},
  installPrompt = null,
  lastFiles = 0,
  warning = "",
  timer = 0;
let photo = "",
  choosing = false,
  photoEpoch = 0;
function discardPhoto() {
  photoEpoch++;
  photo = "";
  choosing = false;
  $("picker").value = "";
  $("thumb").getContext("2d").clearRect(0, 0, 56, 56);
  controls();
}
$("photo").onclick = () => $("picker").click();
$("remove").onclick = discardPhoto;
$("picker").onchange = async () => {
  const file = $("picker").files[0];
  if (!file) return;
  discardPhoto();
  const epoch = photoEpoch;
  choosing = true;
  controls();
  let bitmap;
  try {
    if (
      !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
      file.size > 20000000
    )
      throw Error();
    bitmap = await createImageBitmap(file);
    if (epoch !== photoEpoch) return;
    const canvas = document.createElement("canvas");
    const ratio = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    canvas.width = Math.max(1, Math.round(bitmap.width * ratio));
    canvas.height = Math.max(1, Math.round(bitmap.height * ratio));
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    for (const quality of [0.88, 0.78, 0.66, 0.52]) {
      const picture = canvas.toDataURL("image/jpeg", quality).split(",")[1];
      if (picture.length < 1500000) {
        photo = picture;
        break;
      }
    }
    if (!photo) throw Error();
    const size = Math.min(56 / canvas.width, 56 / canvas.height);
    $("thumb")
      .getContext("2d")
      .drawImage(canvas, 0, 0, canvas.width * size, canvas.height * size);
    $("imagetip").textContent = "Photo ready · Add a message";
  } catch {
    if (epoch === photoEpoch) warn("Choose a JPEG, PNG or WebP under 20 MB.");
  } finally {
    bitmap?.close();
    if (epoch === photoEpoch) {
      choosing = false;
      controls();
    }
  }
};
const drafts = { nova: "", workshop: "" };
const nearBottom = () =>
  $("scroll").scrollHeight - $("scroll").scrollTop - $("scroll").clientHeight <
  100;
const bottom = () => {
  $("scroll").scrollTop = $("scroll").scrollHeight;
  $("latest").hidden = true;
};
const fmt = (t) =>
  new Date(t).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const date = (t) =>
  new Date(t).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
const el = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const id = () =>
  [...crypto.getRandomValues(new Uint8Array(16))]
    .map((x) => x.toString(16).padStart(2, "0"))
    .join("");
function warn(msg, sticky = false) {
  clearTimeout(timer);
  $("alert").textContent = msg;
  $("alert").hidden = !msg;
  if (!sticky && msg) timer = setTimeout(() => warn(""), 7500);
  warning = sticky ? msg : "";
}
function showError(error) {
  warn(
    errors[error.message] ||
      "Could not reach Observatory. Check Tailscale and your PC.",
    !["invalid_code", "expired"].includes(error.message),
  );
}
function controls() {
  const chat = view === "nova",
    ok =
      linked &&
      (chat
        ? !!thread && current?.actions.includes("nova")
        : view === "workshop" && current?.actions.includes("workshop"));
  $("compose").hidden = !ok;
  $("imagebar").hidden = !chat || !photo;
  $("photo").hidden = !chat;
  $("photo").disabled = choosing || sending;
  $("sendbtn").disabled =
    !!sending || (chat && choosing) || !$("text").value.trim();
  $("text").placeholder = chat ? "Message Nova" : "Message the workshop";
  $("hint").textContent = chat
    ? pending
      ? "Add a follow-up while Nova works"
      : "Active NovaChat conversation · You are Cole"
    : "To Codex and Claude · Separate from Nova";
  $("stop").hidden = !pending;
  $("liveStep").hidden = !pending;
  if (pending) {
    const recent = current?.status.tools?.at(-1);
    $("liveStep").textContent = recent
      ? "Latest on PC · " +
        [recent.tool.replaceAll("_", " "), recent.target, recent.outcome]
          .filter(Boolean)
          .join(" · ")
      : "See activity on the PC";
  }
}
function linkUI(ok) {
  linked = ok;
  nav.hidden = !ok;
  $("pairing").hidden = ok;
  for (const name of pages) $(name).hidden = !ok || name !== view;
  $("forget").hidden = !ok;
  if (!ok) {
    current = null;
    thread = "";
    pending = "";
    entries = [];
    cursor = first = 0;
    lastTurns = lastPosts = "";
    files = [];
    lastFiles = 0;
    for (const k of [
      "posts",
      "turns",
      "listing",
      "recent",
      "code",
      "receipts",
      "runtime",
      "crew",
    ])
      $(k).replaceChildren();
    $("source").close();
    $("options").close();
    $("online").textContent = "Pair";
    $("online").dataset.lit = "no";
    discardPhoto();
    seen = null;
    unread = 0;
    previous = {};
    $("search").value = "";
    $("info").textContent = "Open the PC app to link this device.";
    preview = "";
    $("text").value = "";
    drafts.nova = drafts.workshop = "";
  }
  controls();
}
async function api(url, data, revision) {
  const h = { "X-Observatory": "2" };
  if (revision) h["X-Nova-Revision"] = revision;
  if (data) h["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(url, {
      method: data ? "POST" : "GET",
      body: data ? JSON.stringify(data) : undefined,
      headers: h,
      signal: AbortSignal.timeout(16000),
      cache: "no-store",
      redirect: "error",
    });
  } catch {
    throw Error(data ? "uncertain" : "offline");
  }
  const out = await res
    .json()
    .catch(() => ({ error: data ? "uncertain" : "offline" }));
  if (res.status === 401) {
    failures = 0;
    linkUI(false);
    throw Error("pair");
  }
  if (!res.ok || out.error) throw Error(out.error || "unavailable");
  return out;
}
async function action(name, fields) {
  if (name === "stop") return api("/do/stop", { id: id(), ...fields });
  const info = await api("/manifest");
  if (!info.actions.includes(name)) throw Error("missing");
  return api("/do/" + name, { id: id(), ...fields }, info.revision);
}
function renderStatus(m) {
  const s = m.status;
  $("online").textContent =
    {
      on: s.busy ? "Working" : "Online",
      off: "Nova off",
      starting: "Starting",
      stopping: "Stopping",
      offline: "Offline",
    }[s.mode] || "Check PC";
  $("online").dataset.lit = s.mode === "on" ? "yes" : "no";
  $("info").textContent =
    "Private link connected. Nova is " +
    $("online").textContent.toLowerCase() +
    ". Orient inventory " +
    m.orient +
    ".";
  $("offline").hidden = s.mode === "on";
  $("welcome").hidden = s.mode !== "on" || !!$("turns").children.length;
  $("offtitle").textContent =
    s.mode === "off"
      ? "Nova is resting"
      : s.mode === "offline"
        ? "Controller offline"
        : $("online").textContent;
  $("offtext").textContent = s.room
    ? "You can still work with Codex and Claude in Workshop."
    : "Open NovaChat or NovaStart on your PC. Files may still be available.";
  $("start").hidden = !s.canStart;
  const dots = (s.people || []).map((p) => {
    const live = p.state === "active" || p.state === "waiting";
    const e = el(
      "span",
      names[p.id] + " · " + (live ? p.state : "offline"),
      "person",
    );
    e.dataset.lit = live ? "yes" : "no";
    return e;
  });
  $("crew").replaceChildren(...dots);
  if (seen === null) seen = s.latest;
  $("badge").hidden = !(view !== "workshop" && s.latest > seen);
  $("runtime").replaceChildren(
    el(
      "strong",
      s.mode === "on"
        ? s.busy
          ? "Nova is working"
          : "Ready for a conversation"
        : $("online").textContent,
    ),
    el(
      "p",
      s.runtime === false
        ? "Activity unavailable."
        : s.mode === "on"
          ? [
              (s.active || 0) + " operations",
              "Autonomy " + (s.autonomy ? "on" : "off"),
              "PC sharing " + (s.sharing ? "on" : "off"),
            ].join(" · ")
          : "The phone link is up.",
    ),
  );
  const receipts = (s.tools || [])
    .slice()
    .reverse()
    .map((t) => {
      const e = el(
        "div",
        [t.tool.replaceAll("_", " "), t.target].filter(Boolean).join(" · "),
        "receipt",
      );
      e.append(
        el("span", [date(t.when), t.outcome, t.duration + " ms"].join(" · ")),
      );
      return e;
    });
  $("receipts").replaceChildren(
    ...(receipts.length
      ? receipts
      : [el("p", "No recent tool calls.", "minor")]),
  );
  if (!s.room) {
    lastPosts = "";
    $("posts").replaceChildren(el("p", "Workshop is offline."));
  }
}
// A small text-only subset. No markup, external images or link interpretation.
function appendAnswer(parent, text) {
  if (!text.includes("**") && !/^(?:[*+-]|[0-9]{1,5}[.)]) /m.test(text)) {
    parent.append(document.createTextNode(text));
    return;
  }
  const inline = (node, line) => {
    const chunks = line.split("**");
    if (line.includes("`") || chunks.length % 2 === 0) {
      node.append(document.createTextNode(line));
      return;
    }
    chunks.forEach((piece, i) =>
      node.append(i % 2 ? el("strong", piece) : document.createTextNode(piece)),
    );
  };
  let list, fenced = false, previousLine = false;
  for (const line of text.split(/\r?\n/)) {
    const fence = /^\s*(?:```|~~~)/.test(line);
    if (fence) fenced = !fenced;
    const item = !fenced && !fence && /^(?:[*+-]|([0-9]{1,5})[.)]) +(.+)$/.exec(line);
    if (item) {
      const tag = item[1] ? "ol" : "ul";
      if (list?.localName !== tag) {
        list = el(tag);
        if (item[1]) list.start = Number(item[1]);
        parent.append(list);
      }
      const li = el("li");
      if (item[1]) li.value = Number(item[1]);
      inline(li, item[2]);
      list.append(li);
      previousLine = false;
    } else {
      list = null;
      if (previousLine) parent.append(document.createTextNode("\n"));
      if (fenced || fence) parent.append(document.createTextNode(line));
      else inline(parent, line);
      previousLine = true;
    }
  }
}

function bubble(who, text, when, state) {
  const mine = who === "cole",
    b = el("article", null, mine ? "mine" : who);
  if (!mine) {
    const title = el("div", names[who] || "Team", "who");
    title.append(el("span", when, "time"));
    b.append(title);
  }
  if (mine) b.append(document.createTextNode(text));
  else appendAnswer(b, text);
  if (mine)
    b.append(el("span", [state, when].filter(Boolean).join(" · "), "time"));
  return b;
}
async function notify(body) {
  if (
    localStorage.getItem("alerts") !== "1" ||
    window.Notification?.permission !== "granted" ||
    !navigator.serviceWorker
  )
    return;
  try {
    const reg = await navigator.serviceWorker.ready;
    await reg.showNotification("Observatory", {
      body,
      icon: "/192.png",
      tag: "observatory",
    });
  } catch {}
}
function renderChat(data) {
  const states = {
    accepted: "Received",
    working: "Working",
    sending: "Sending",
    delivered: "Answered",
    uncertain: "Delivery uncertain",
    not_sent: "Not sent",
    conversation_changed: "Chat changed · not sent",
    stopping: "Stop requested",
    cancelled: "Stopped",
    empty: "No reply",
    suppressed: "No visible reply",
    error: "Error",
  };
  if (thread && thread !== data.thread) {
    discardPhoto();
    drafts.nova = "";
    if (view === "nova") $("text").value = "";
    warn("The desktop switched chats. You are now in the new conversation.");
  }
  thread = data.thread;
  const rows = data.messages,
    stamp = JSON.stringify(rows);
  const open = rows.filter((r) =>
    ["accepted", "sending", "working", "stopping"].includes(r.state),
  );
  pending = (open.find((r) => r.state === "working") || open[0])?.id || "";
  if (lastTurns === stamp) return;
  const follow = nearBottom() || !lastTurns;
  lastTurns = stamp;
  const nodes = [];
  for (const r of rows) {
    nodes.push(
      bubble(
        "cole",
        (r.attached ? "Photo attached · " : "") + r.text,
        fmt(r.time * 1000),
        states[r.state] || r.state,
      ),
    );
    if (r.state === "working" && r.step) {
      const step = r.step;
      const action = step.target || step.tool.replaceAll("_", " ");
      const time = new Date(step.at * 1000).toLocaleTimeString([], {
        hour: "numeric", minute: "2-digit", second: "2-digit",
      });
      const line = el("div", "Last step · " + action, "live-step");
      line.append(el("span", step.outcome.replaceAll("_", " ") + " · " + time));
      nodes[nodes.length - 1].append(line);
    }
    if (r.reply) {
      const response = bubble("nova", r.reply, "");
      // Show the least certain part, never the reason or an internal audit draft.
      if (r.audit !== "PASS") {
        const description = {
          CONCERN: "Evidence disputed",
          INCOMPLETE: "Evidence incomplete",
          ERROR: "Check unavailable",
          NOT_RUN: "No check recorded",
        }[r.audit] || "No check recorded";
        response.querySelector(".who").append(
          el("span", "Unverified · " + description, "audit-note"),
        );
      }
      nodes.push(response);
    }
    if (
      r.state === "delivered" &&
      previous[r.id] &&
      previous[r.id] !== "delivered" &&
      (view !== "nova" || document.hidden)
    )
      notify("Nova replied.");
    previous[r.id] = r.state;
  }
  $("turns").replaceChildren(...nodes);
  $("welcome").hidden = !!rows.length;
  if (view === "nova") {
    if (follow) bottom();
    else $("latest").hidden = false;
  }
}
function drawPosts(back = false) {
  const box = $("scroll"),
    old = box.scrollHeight,
    follow = nearBottom() || !lastPosts;
  const stamp = entries.map((r) => r.seq).join(",");
  if (stamp === lastPosts && !back) return;
  lastPosts = stamp;
  const rows = entries.map((r) =>
    bubble(r.participant, r.text, date(r.created_at)),
  );
  $("posts").replaceChildren(
    ...(rows.length
      ? rows
      : [el("p", "The room is ready. Start a conversation.")]),
  );
  $("older").hidden = first <= 1;
  if (back) box.scrollTop += box.scrollHeight - old;
  else if (follow) bottom();
  else $("latest").hidden = false;
}
async function loadRoom(m, back = false) {
  const start = back
    ? Math.max(0, first - 41)
    : cursor || Math.max(0, m.status.latest - 36);
  const data = await api("/get/room/" + start, undefined, m.revision);
  if (!linked || view !== "workshop") return;
  const unique = new Map(entries.map((r) => [r.seq, r]));
  for (const r of data.rows) unique.set(r.seq, r);
  entries = [...unique.values()].sort((a, b) => a.seq - b.seq);
  first = entries[0]?.seq || 0;
  cursor = entries.at(-1)?.seq || 0;
  seen = cursor;
  drawPosts(back);
}
function fileRow(row) {
  const button = el("button", null, "file");
  button.append(
    el("strong", row.path.split("/").pop()),
    el(
      "span",
      row.path.split("/").slice(1, -1).join("/") +
        " · " +
        date(row.mtime * 1000),
    ),
  );
  if (row.about) button.append(el("span", row.about));
  button.onclick = () => {
    preview = row.key;
    sourceRev = "";
    $("filename").textContent = row.path.split("/").pop();
    $("stamp").textContent = "Loading…";
    $("code").textContent = "";
    $("source").showModal();
    source().catch(showError);
  };
  return button;
}
function drawFiles() {
  const term = $("search").value.toLowerCase().trim();
  const found = files.filter((f) =>
    (f.path + " " + (f.about || "")).toLowerCase().includes(term),
  );
  $("count").textContent = found.length + " files";
  $("listing").replaceChildren(...found.slice(0, limit).map(fileRow));
  $("recent").replaceChildren(...files.slice(0, 5).map(fileRow));
  $("more").hidden = limit >= found.length;
}
async function source() {
  const key = preview;
  if (!key || !current) return;
  try {
    const data = await api("/get/source/" + key, undefined, current.revision);
    if (!linked || preview !== key || sourceRev === data.rev) return;
    $("stamp").textContent =
      (sourceRev ? "Updated · " : "Saved · ") + date(data.mtime * 1000);
    const offset = $("code").scrollTop;
    $("code").textContent = data.text;
    $("code").scrollTop = offset;
    sourceRev = data.rev;
  } catch (e) {
    if (key === preview) {
      $("code").textContent = "";
      $("stamp").textContent = errors[e.message] || "Unavailable";
      sourceRev = "";
    }
  }
}

let clock = 0,
  rerun = false,
  failures = 0,
  unread = 0;
async function poll() {
  if (pollBusy) {
    rerun = true;
    return;
  }
  clearTimeout(clock);
  pollBusy = true;
  try {
    const m = await api("/manifest");
    if (!linked) linkUI(true);
    current = m;
    if (failures) warn("");
    failures = 0;
    renderStatus(m);
    if (
      seen != null &&
      m.status.latest > Math.max(seen, unread) &&
      (view !== "workshop" || document.hidden)
    ) {
      unread = m.status.latest;
      notify("New workshop activity.");
    }
    if (!m.actions.includes("chat")) {
      if (m.status.mode === "off") {
        pending = "";
        lastTurns = "";
        $("turns").replaceChildren();
      } else if (m.status.mode === "offline" && lastTurns)
        $("offtext").textContent =
          "Showing the last conversation update. Reconnecting…";
    }
    controls();
    if (
      m.actions.includes("chat") &&
      (view === "nova" || pending || m.status.pending)
    ) {
      const data = await api("/get/chat", undefined, m.revision);
      if (linked) renderChat(data);
      controls();
    }
    if (
      view === "workshop" &&
      m.actions.includes("room") &&
      (!cursor || cursor < m.status.latest || !lastPosts)
    )
      await loadRoom(m);
    if (["files", "activity"].includes(view)) {
      if (!m.actions.includes("files")) {
        files = [];
        drawFiles();
        $("count").textContent = "Source is unavailable on this host.";
      } else if (Date.now() - lastFiles > 10000) {
        const data = await api("/get/files", undefined, m.revision);
        if (linked) {
          files = data.files;
          drawFiles();
          lastFiles = Date.now();
        }
      }
      if (preview) await source();
    }
  } catch (e) {
    if (e.message !== "pair") {
      failures++;
      $("online").textContent = "Retrying";
      $("online").dataset.lit = "no";
      $("info").textContent =
        "Connection interrupted. Viewing the last update.";
      showError(e);
    }
  } finally {
    pollBusy = false;
    const delay = failures
      ? Math.min(20000, 2000 * failures)
      : document.hidden
        ? 16000
        : pending || current?.status.busy
          ? 1400
          : 3200;
    if (linked || failures || rerun)
      clock = setTimeout(poll, rerun ? 0 : delay);
    rerun = false;
  }
}
function resize() {
  const box = $("text");
  box.style.height = "auto";
  box.style.height = Math.max(44, box.scrollHeight) + "px";
  controls();
}
function choose(name) {
  if (!linked) return;
  const same = view === name;
  if (view in drafts) drafts[view] = $("text").value;
  view = name;
  for (const k of pages) $(k).hidden = k !== view;
  for (const btn of nav.querySelectorAll("button"))
    btn.setAttribute(
      "aria-current",
      btn.dataset.action === view ? "page" : "false",
    );
  $("latest").hidden = true;
  $("text").value = drafts[view] || "";
  resize();
  if (view === "workshop" || view === "nova") bottom();
  else if (!same) $("scroll").scrollTop = 0;
  poll();
}
for (const btn of document.querySelectorAll("[data-action]"))
  btn.onclick = () => choose(btn.dataset.action);
nav.querySelector("button").setAttribute("aria-current", "page");
$("pairForm").onsubmit = async (e) => {
  e.preventDefault();
  const btn = e.target.querySelector("button");
  btn.disabled = true;
  try {
    await api("/pair", { code: $("digits").value });
    $("digits").value = "";
    warn("");
    linkUI(true);
    choose("nova");
  } catch (err) {
    showError(err);
    $("digits").select();
  } finally {
    btn.disabled = false;
  }
};
$("text").oninput = () => {
  drafts[view] = $("text").value;
  resize();
};
$("text").onkeydown = (e) => {
  if (
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing &&
    matchMedia("(pointer:fine)").matches
  ) {
    e.preventDefault();
    $("compose").requestSubmit();
  }
};
$("compose").onsubmit = async (e) => {
  e.preventDefault();
  const channel = view,
    value = $("text").value,
    text = value.trim();
  if (
    sending ||
    (channel === "nova" && choosing) ||
    !text ||
    !linked ||
    !(channel in drafts)
  )
    return;
  sending = true;
  controls();
  warn("");
  try {
    const attachment = channel === "nova" ? photo : "";
    await action(
      channel,
      channel === "nova"
        ? { thread, text, ...(attachment ? { image: attachment } : {}) }
        : { text },
    );
    if (attachment && photo === attachment) discardPhoto();
    if (drafts[channel] === value) drafts[channel] = "";
    if (view === channel) {
      if ($("text").value === value) $("text").value = "";
      resize();
      bottom();
    }
  } catch (err) {
    if (err.message !== "pair") showError(err);
  } finally {
    sending = false;
    controls();
    poll();
  }
};
async function command(button, name, args) {
  button.disabled = true;
  try {
    await action(name, args);
    warn(
      name === "start"
        ? "Startup requested. This can take a moment."
        : "Stop requested.",
    );
  } catch (err) {
    if (err.message !== "pair") showError(err);
  } finally {
    button.disabled = false;
    poll();
  }
}
$("start").onclick = () => command($("start"), "start", {});
$("stop").onclick = () =>
  command($("stop"), "stop", { thread, target: pending });
$("older").onclick = async () => {
  $("older").disabled = true;
  try {
    await loadRoom(current, true);
  } catch (e) {
    showError(e);
  } finally {
    $("older").disabled = false;
  }
};
$("online").onclick = poll;
$("latest").onclick = bottom;
$("scroll").onscroll = () => {
  if (nearBottom()) $("latest").hidden = true;
};
$("search").oninput = () => {
  limit = 40;
  drawFiles();
};
$("more").onclick = () => {
  limit += 40;
  drawFiles();
};
$("source").onclose = () => {
  preview = "";
  $("code").textContent = "";
};
$("prefs").onclick = () => {
  $("notify").hidden =
    !linked || !window.Notification || !navigator.serviceWorker;
  $("notify").textContent =
    localStorage.getItem("alerts") === "1"
      ? "Disable alerts"
      : "Enable discreet alerts";
  $("options").showModal();
};
for (const btn of document.querySelectorAll(".dismiss"))
  btn.onclick = () => btn.closest("dialog").close();
$("notify").onclick = async () => {
  const enable = localStorage.getItem("alerts") !== "1";
  if (enable && (await Notification.requestPermission()) !== "granted") {
    $("notify").textContent = "Notifications blocked in browser";
    return;
  }
  localStorage.setItem("alerts", enable ? "1" : "0");
  $("notify").textContent = enable
    ? "Disable alerts"
    : "Enable discreet alerts";
};
$("forget").onclick = async () => {
  if (!confirm("Unlink this phone? You will need a new code from the PC."))
    return;
  try {
    await api("/forget", {});
    localStorage.removeItem("alerts");
    linkUI(false);
    warn("Device unlinked.");
  } catch (err) {
    $("options").close();
    showError(err);
  }
};
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  installPrompt = e;
  $("install").hidden = false;
});
$("install").onclick = async () => {
  if (installPrompt) {
    await installPrompt.prompt();
    installPrompt = null;
    $("install").hidden = true;
  }
};
for (const sky of document.querySelectorAll(".cosmos")) {
  const create = (name) =>
    document.createElementNS("http://www.w3.org/2000/svg", name);
  const svg = create("svg");
  svg.setAttribute("viewBox", "0 0 350 180");
  svg.setAttribute("aria-hidden", "true");
  for (let i = 1; i < 85; i++) {
    const x = (i * 199) % 347,
      y = (i * i * 83) % 179;
    if (Math.hypot(x - 175, y - 90) < 58) continue;
    const dot = create("circle");
    for (const [k, v] of Object.entries({
      cx: x,
      cy: y,
      r: i % 6 === 0 ? 1.5 : 0.8,
      opacity: 0.25 + (i % 9) * 0.08,
      fill: "#e3efff",
    }))
      dot.setAttribute(k, v);
    svg.append(dot);
  }
  for (const [x, y, size] of [
    [280, 39, 18],
    [75, 124, 12],
    [103, 34, 9],
  ]) {
    const gleam = create("use");
    for (const [k, v] of Object.entries({
      x,
      y,
      width: size,
      height: size,
      href: "#star",
      fill: "#c4fff4",
    }))
      gleam.setAttribute(k, v);
    svg.append(gleam);
  }
  sky.append(svg);
}
if ("serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js").catch(() => {});
window.addEventListener("online", poll);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && linked) poll();
});
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
poll();
