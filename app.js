const $ = (id) => document.getElementById(id);
 
// Django sends a CSRF token in a cookie; Flask simply ignores the header
function getCookie(name) {
  const part = document.cookie.split("; ")
    .find((c) => c.startsWith(name + "="));
  return part ? decodeURIComponent(part.split("=")[1]) : "";
}
 
// Turn the error JSON of Flask ({"error": "..."}) or of Django REST
// Framework ({"field": ["..."]}) into one readable message
function errorMessage(data) {
  if (data.error) return data.error;
  if (data.detail) return data.detail;
  const key = Object.keys(data)[0];
  if (!key) return "Request failed";
  const value = Array.isArray(data[key]) ? data[key][0] : data[key];
  return key + ": " + value;
}
 
// One helper for every API call
async function api(url, method = "GET", body) {
  const res = await fetch(url, {
    method: method,
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCookie("csrftoken"),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errorMessage(data));
  return data;
}
 
function showError(msg) { $("error").textContent = msg || ""; }
 
function showApp(username) {
  $("auth-box").hidden = !!username;
  $("app-box").hidden = !username;
  if (username) {
    $("who").textContent = username;
    loadStudents();
  }
}
 
async function auth(kind) {            // kind = "login" or "register"
  try {
    showError();
    const data = await api("/api/" + kind, "POST", {
      username: $("username").value,
      password: $("password").value,
    });
    $("password").value = "";
    showApp(data.username);
  } catch (err) { showError(err.message); }
}
 
async function loadStudents() {
  try {
    renderStudents(await api("/api/students"));
  } catch (err) { showError(err.message); }
}
 
function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}
 function renderStudents(students) {
  const body = $("student-body");
  body.innerHTML = "";
  students.forEach((s) => {
    const tr = document.createElement("tr");
    const status = cell(s.status);
    status.className = s.status === "At risk" ? "risk" : "ok";
 
    const prediction = cell("-");
    const actions = document.createElement("td");
 
    const predictBtn = document.createElement("button");
    predictBtn.textContent = "Predict";
    predictBtn.className = "alt";
    predictBtn.onclick = async () => {
      try {
        showError();
        const r = await api("/api/students/" + s.id + "/predict");
        prediction.textContent = r.pass_chance + "% (" + r.risk + ")";
      } catch (err) { showError(err.message); }
    };
 
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.className = "danger";
    del.onclick = async () => {
      await api("/api/students/" + s.id, "DELETE");
      loadStudents();
    };
    actions.append(predictBtn, " ", del);
 
    tr.append(cell(s.name), cell(s.hours), cell(s.attendance + "%"),
              cell(s.previous), status, prediction, actions);
    body.append(tr);
  });
  $("summary").textContent = students.length + " students";
}


  
 
$("auth-form").onsubmit = (e) => { e.preventDefault(); auth("login"); };
$("register-btn").onclick = () => auth("register");
 
$("logout-btn").onclick = async () => {
  await api("/api/logout", "POST");
  showApp(null);
};
 
$("student-form").onsubmit = async (e) => {
  e.preventDefault();
  try {
    showError();
    await api("/api/students", "POST", {
      name: $("f-name").value,
      hours: $("f-hours").value,
      attendance: $("f-att").value,
      previous: $("f-prev").value,
    });
    e.target.reset();
    loadStudents();
  } catch (err) { showError(err.message); }
};
 
// On page load: am I already logged in?
api("/api/me").then((d) => showApp(d.username)).catch(() => showApp(null));
