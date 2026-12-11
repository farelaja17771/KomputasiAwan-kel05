const $ = s => document.querySelector(s), root = $("#root");
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let token = localStorage.getItem("token"), user = JSON.parse(localStorage.getItem("user") || "null");
const DEPTS = ["Informatika", "Sistem Informasi", "Teknik Komputer", "Data Science", "Teknologi Informasi"];
const CATS = ["Cloud Computing", "Artificial Intelligence", "Cybersecurity", "Software Engineering"];
const LBL = { OPEN: "OPEN", FULL: "KUOTA PENUH", DARURAT: "DARURAT: SISA", CONFIRMED: "Terkonfirmasi", CANCELLED: "Dibatalkan" };

async function api(path, method = "GET", body) {          // semua komunikasi FE -> BE lewat HTTP
  let res;
  try {
    res = await fetch(API_BASE + path, { method, body: body ? JSON.stringify(body) : undefined,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) } });
  } catch (e) { throw new Error("Back-end tidak dapat dihubungi. Periksa alamat API_BASE dan server back-end."); }
  const d = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(d.detail || `Permintaan gagal (HTTP ${res.status})`);
  return d;
}
const go = h => { location.hash = h; };
const msg = (id, t, ok) => { const el = $(id); el.className = "err" + (ok ? " okm" : ""); el.textContent = t; };
const badge = e => `<span class="tag t-${e.status}">${e.status === "DARURAT" ? "DARURAT: SISA " + e.quota_remaining : LBL[e.status]}</span>`;

/* ---------- Auth ---------- */
function loginView() {
  root.innerHTML = `<div class="auth"><div class="box"><div class="logo">CEH</div><h1 class="ct">Selamat datang kembali</h1><p class="ct mu" style="margin:4px 0 0">Masuk untuk mendaftar seminar kampus</p>
  <label>Email kampus</label><input id="em" placeholder="nama@student.ac.id"><label>Kata sandi</label><input id="pw" type="password" placeholder="Masukkan kata sandi">
  <button class="btn" id="go" style="margin-top:16px">Masuk</button><div id="m" class="hide"></div>
  <p class="ct mu">Belum punya akun? <a href="#register">Daftar</a></p><p class="ct" style="margin:0"><a href="#tim">Tentang Tim</a></p></div></div>`;
  $("#go").onclick = async () => { try { const d = await api("/auth/login", "POST", { email: $("#em").value, password: $("#pw").value });
    token = d.token; user = d.user; localStorage.setItem("token", token); localStorage.setItem("user", JSON.stringify(user));
    go(user.role === "admin" ? "admin/ringkasan" : "dashboard"); } catch (e) { $("#m").classList.remove("hide"); msg("#m", e.message); } };
}
function registerView() {
  root.innerHTML = `<div class="auth"><div class="box"><div class="logo">CEH</div><h1 class="ct">Buat akun peserta</h1><p class="ct mu" style="margin:4px 0 0">Isi data diri untuk registrasi</p>
  <label>Nama lengkap</label><input id="n" placeholder="Nama lengkap"><div class="two"><div><label>NIM</label><input id="nim" placeholder="Angka NIM"></div>
  <div><label>Departemen</label><select id="dp"><option value="">Pilih departemen</option>${DEPTS.map(d => `<option>${d}</option>`).join("")}</select></div></div>
  <label>Email kampus</label><input id="em" placeholder="nama@student.ac.id"><label>Kata sandi</label><input id="pw" type="password" placeholder="Buat kata sandi">
  <label>Konfirmasi kata sandi</label><input id="pw2" type="password" placeholder="Ulangi kata sandi"><button class="btn" id="go" style="margin-top:16px">Daftar</button><div id="m" class="hide"></div>
  <p class="ct mu">Sudah punya akun? <a href="#login">Masuk</a></p><p class="ct" style="margin:0"><a href="#tim">Tentang Tim</a></p></div></div>`;
  $("#go").onclick = async () => { $("#m").classList.remove("hide"); try { await api("/auth/register", "POST", { name: $("#n").value, nim: $("#nim").value, department: $("#dp").value,
    email: $("#em").value, password: $("#pw").value, confirm_password: $("#pw2").value }); msg("#m", "Registrasi berhasil, silakan masuk", true); setTimeout(() => go("login"), 900);
  } catch (e) { msg("#m", e.message); } };
}

/* ---------- Shell ---------- */
function shell(active, title, sub, html, extra = "") {
  const adm = user.role === "admin";
  const nav = (adm ? [["admin/ringkasan", "Ringkasan"], ["admin/event", "Kelola Event"], ["admin/peserta", "Peserta"], ["admin/registrasi", "Registrasi"], ["admin/validasi", "Validasi Tiket"], ["tim", "Tentang Tim"]]
    : [["dashboard", "Dashboard"], ["katalog", "Katalog Event"], ["tiket", "Tiket Saya"], ["profil", "Profil"], ["tim", "Tentang Tim"]]);
  root.innerHTML = `<div class="app"><aside class="side"><div class="brand">CAMPUS EVENT HUB</div>${nav.map(([h, t]) => `<a class="nav ${active === h ? "on" : ""}" href="#${h}">${t}</a>`).join("")}
  <div class="who">${esc(user.name)} · ${adm ? "Admin / Panitia" : "Peserta"}</div></aside><main class="main"><div class="top"><div><h2>${title}</h2><div class="mu">${sub}</div></div>
  <div class="acts">${extra}<button class="btn o s" id="out">Keluar</button></div></div>${html}</main></div>`;
  $("#out").onclick = () => { token = null; user = null; localStorage.clear(); go("login"); };
}

/* ---------- Peserta ---------- */
const eventCard = e => { const used = e.quota_total - e.quota_remaining, pct = Math.round(used / e.quota_total * 100);
  return `<div class="card"><div class="row mono mu" style="font-size:11px"><span>${e.id} // ${esc(e.category.toUpperCase())}</span>${badge(e)}</div>
  <h3 style="margin:10px 0 4px">${esc(e.title)}</h3><div class="mu" style="font-size:13px">Pembicara: ${esc(e.speaker)}</div>
  <div class="meta">${e.date} (${e.time} WIB)<br>${esc(e.location)}</div><div class="row mono" style="font-size:12px"><span>Keterisian: ${used}/${e.quota_total} kursi</span><span>${pct}%</span></div>
  <div class="prog"><i style="width:${pct}%"></i></div><div class="acts"><button class="btn o" onclick="go('event/${e.id}')">Detail Agenda</button>
  ${e.status === "FULL" ? `<button class="btn d" disabled>Tutup (Full)</button>` : `<button class="btn" onclick="go('event/${e.id}')">Daftar Tiket →</button>`}</div></div>`; };

function filtersHTML() { return `<div class="filters"><input id="q" placeholder="Cari judul seminar, topik, pemateri..."><select id="cat"><option value="">Kategori: semua bidang</option>${CATS.map(c => `<option>${c}</option>`).join("")}</select>
  <select id="st"><option value="">Status: semua</option><option value="OPEN">OPEN</option><option value="DARURAT">DARURAT</option><option value="FULL">FULL</option></select></div><div class="grid" id="evs"></div>`; }
async function loadEvents() { const p = new URLSearchParams({ q: $("#q").value, category: $("#cat").value, status_filter: $("#st").value });
  const l = await api("/events?" + p); $("#evs").innerHTML = l.map(eventCard).join("") || '<p class="mu">Tidak ada event yang cocok</p>'; }
function bindFilters() { ["#q", "#cat", "#st"].forEach(s => $(s).oninput = loadEvents); loadEvents(); }

async function dashboard() {
  const s = await api("/stats"), r = await api("/registrations");
  shell("dashboard", "Dashboard", "Ringkasan agenda dan pendaftaran Anda", `<div class="stats"><div class="card stat"><div class="mu">Agenda aktif</div><div class="v">${s.agenda_aktif}</div></div>
  <div class="card stat"><div class="mu">Tiket saya</div><div class="v" style="color:var(--main)">${s.tiket_saya}</div></div><div class="card stat"><div class="mu">Kuota tersisa (semua event)</div><div class="v" style="color:var(--ok)">${s.kuota_tersisa}</div></div></div>
  ${filtersHTML()}<h3 style="margin:20px 0 4px">Aktivitas terbaru</h3>${r.slice(0, 5).map(x => `<div class="item"><span>Pendaftaran ${x.event_id} ${x.status === "CANCELLED" ? "dibatalkan" : "terkonfirmasi"}</span><span class="mono mu">${LBL[x.status]}</span></div>`).join("") || '<p class="mu">Belum ada aktivitas</p>'}`);
  bindFilters();
}
function katalog() { shell("katalog", "Katalog Event", "Semua seminar dan workshop kampus", filtersHTML()); bindFilters(); }

async function eventDetail(id) {
  let e; try { e = await api("/events/" + id); } catch (x) { return go("katalog"); }
  const used = e.quota_total - e.quota_remaining, pct = Math.round(used / e.quota_total * 100);
  shell("katalog", esc(e.title), `<span class="mono">Katalog Event / ${e.id}</span>`, `<div class="detail"><div><div class="acts" style="margin-bottom:10px"><span class="tag cat">${esc(e.category.toUpperCase())}</span>${badge(e)}</div>
  <p class="mu">Pembicara: ${esc(e.speaker)}</p><div class="two"><div class="card"><div class="mu">Tanggal & waktu</div><div class="mono">${e.date}<br>${e.time} WIB</div></div><div class="card"><div class="mu">Lokasi</div><div class="mono">${esc(e.location)}</div></div></div>
  <div class="card" style="margin-top:12px"><h3>Deskripsi</h3><p class="mu">${esc(e.description)}</p></div></div>
  <div class="card"><h3>Daftar Seminar</h3><div class="row mono" style="margin-top:10px"><span>Keterisian</span><span>${used}/${e.quota_total}</span></div><div class="prog"><i style="width:${pct}%"></i></div>
  <div class="mu" style="font-size:12px">${e.quota_remaining} kursi tersisa · kuota divalidasi otomatis</div><div class="meta">Peserta<br><b>${esc(user.name)}</b><br>NIM ${esc(user.nim)}</div>
  <button class="btn" id="reg" ${e.status === "FULL" ? "disabled" : ""}>Daftar Tiket →</button><button class="btn o" style="margin-top:8px" onclick="go('katalog')">Kembali ke katalog</button><div id="m" class="hide"></div></div></div>`);
  $("#reg").onclick = async () => { try { await api("/registrations", "POST", { event_id: id }); go("tiket"); } catch (x) { $("#m").classList.remove("hide"); msg("#m", x.message); } };
}

async function tiket() {
  const r = await api("/registrations");
  shell("tiket", "Tiket Saya", "Pas tiket digital untuk seminar yang Anda ikuti", `<div id="dlg"></div>` + (r.map(x => `<div class="card printme" style="margin-bottom:12px"><div class="row" style="align-items:flex-start;justify-content:flex-start;gap:16px">
  <div class="qr">QR CODE</div><div style="flex:1"><span class="tag t-${x.status}">${LBL[x.status].toUpperCase()}</span><h3 style="margin:8px 0">${esc(x.event_title)}</h3>
  <div class="mono mu" style="font-size:12px">${x.event_date} · ${x.event_time} WIB · ${esc(x.event_location)}</div><div class="mono" style="margin:8px 0">Kode: <b style="color:var(--main)">${x.code}</b>${x.attended ? " · HADIR" : ""}</div>
  ${x.status === "CONFIRMED" ? `<div class="acts"><button class="btn s" onclick="window.print()">Unduh PDF</button><button class="btn o s" onclick="window.print()">Cetak</button><button class="btn d s" onclick="konfirmBatal('${x.id}')">Batalkan</button></div>` : ""}</div></div></div>`).join("") || '<p class="mu">Belum ada tiket</p>'));
}
window.konfirmBatal = id => { $("#dlg").innerHTML = `<div class="card" style="max-width:420px;margin-bottom:12px"><h3>Batalkan pendaftaran?</h3><p class="mu">Tiket dihapus dan 1 kursi dikembalikan ke kuota event.</p>
  <button class="btn d" id="yes">Ya, batalkan</button><button class="btn o" style="margin-top:8px" onclick="document.getElementById('dlg').innerHTML=''">Kembali</button></div>`;
  $("#yes").onclick = async () => { await api("/registrations/" + id, "DELETE"); tiket(); }; };
function profil() { shell("profil", "Profil", "Data akun peserta", `<div class="card" style="max-width:480px">${[["Nama", user.name], ["NIM", user.nim], ["Departemen", user.department], ["Email", user.email]].map(([k, v]) => `<div class="row" style="padding:8px 0"><span class="mu">${k}</span><b>${esc(v)}</b></div>`).join("")}</div>`); }

/* ---------- Admin ---------- */
const tabs = a => `<div class="tabs">${[["ringkasan", "Ringkasan"], ["event", "Event"], ["peserta", "Peserta"], ["registrasi", "Registrasi & Presensi"], ["validasi", "Validasi Tiket"]].map(([h, t]) => `<a class="${a === h ? "on" : ""}" href="#admin/${h}">${t}</a>`).join("")}</div>`;
async function admin(tab) {
  const A = (html, extra) => shell("admin/" + tab, "Admin Backoffice", "Kelola event, peserta, dan registrasi", tabs(tab) + html, extra);
  if (tab === "event") {
    const l = await api("/events");
    A(`<div id="form"></div><div class="card"><table><tr><th>ID</th><th>Judul</th><th>Tanggal</th><th>Sisa kuota</th><th>Status</th><th>Aksi</th></tr>${l.map(e => `<tr><td class="mono">${e.id}</td><td>${esc(e.title)}</td><td class="mono">${e.date}</td><td class="mono">${e.quota_remaining}</td>
    <td>${badge(e)}</td><td><a onclick="formEvent('${e.id}')">Edit</a> · <a style="color:var(--bad)" onclick="hapusEvent('${e.id}')">Hapus</a></td></tr>`).join("")}</table></div><p class="mu">Hapus hanya untuk event tanpa registrasi aktif</p>`, `<button class="btn s" onclick="formEvent()">+ Event Baru</button>`);
  } else if (tab === "peserta") {
    const l = await api("/participants"); A(`<div class="card"><table><tr><th>ID</th><th>Nama</th><th>NIM</th><th>Departemen</th><th>Email</th></tr>${l.map(u => `<tr><td class="mono">${u.id}</td><td>${esc(u.name)}</td><td class="mono">${esc(u.nim)}</td><td>${esc(u.department)}</td><td>${esc(u.email)}</td></tr>`).join("")}</table></div>`);
  } else if (tab === "registrasi") {
    const l = await api("/registrations"); A(`<div class="card"><table><tr><th>Kode</th><th>Peserta</th><th>Event</th><th>Status</th><th>Hadir</th></tr>${l.map(x => `<tr><td class="mono">${x.code}</td><td>${esc(x.user_name)}</td><td>${esc(x.event_title)}</td>
    <td><span class="tag t-${x.status}">${LBL[x.status]}</span></td><td><input type="checkbox" style="width:auto;min-height:0" ${x.attended ? "checked" : ""} ${x.status !== "CONFIRMED" ? "disabled" : ""} onchange="hadir('${x.id}',this.checked)"></td></tr>`).join("")}</table></div>`);
  } else if (tab === "validasi") {
    A(`<div class="card" style="max-width:460px"><label style="margin-top:0">Kode tiket</label><input id="kode" class="mono" placeholder="mis. A1B2C3"><button class="btn" id="cek" style="margin-top:12px">Validasi</button><div id="m" class="hide"></div><div id="hasil"></div></div>`);
    $("#cek").onclick = async () => { try { const x = await api("/registrations/code/" + encodeURIComponent($("#kode").value)); $("#m").className = "hide";
      $("#hasil").innerHTML = `<div class="meta">${esc(x.user_name)} · NIM ${esc(x.nim)}<br>${esc(x.event_title)}<br>Status: ${LBL[x.status]}${x.attended ? " · sudah hadir" : ""}</div>${x.status === "CONFIRMED" && !x.attended ? `<button class="btn" onclick="hadir('${x.id}',true).then(()=>admin('validasi'))">Tandai hadir</button>` : ""}`;
    } catch (e) { $("#hasil").innerHTML = ""; msg("#m", e.message); } };
  } else {
    const s = await api("/stats"), l = await api("/events");
    A(`<div class="stats"><div class="card stat"><div class="mu">Agenda aktif</div><div class="v">${s.agenda_aktif}</div></div><div class="card stat"><div class="mu">Total pendaftar</div><div class="v" style="color:var(--main)">${s.total_pendaftar}</div></div>
    <div class="card stat"><div class="mu">Kuota tersisa</div><div class="v" style="color:var(--ok)">${s.kuota_tersisa}</div></div></div><div class="grid">${l.map(eventCard).join("")}</div>`);
  }
}
window.hadir = (id, v) => api(`/registrations/${id}/attendance?attended=${v}`, "PUT").catch(e => alert(e.message));
window.hapusEvent = async id => { try { await api("/events/" + id, "DELETE"); admin("event"); } catch (e) { alert(e.message); } };
window.formEvent = async id => {
  const e = id ? await api("/events/" + id) : { title: "", speaker: "", category: CATS[0], date: "", time: "", location: "", quota_total: 50, description: "" };
  const f = (k, l, t = "text") => `<div><label>${l}</label><input id="f-${k}" type="${t}" value="${esc(e[k])}"></div>`;
  $("#form").innerHTML = `<div class="card" style="margin-bottom:12px"><h3>${id ? "Edit " + id : "Event baru"}</h3><div class="two">${f("title", "Judul")}${f("speaker", "Pembicara")}
  <div><label>Kategori</label><select id="f-category">${CATS.map(c => `<option ${c === e.category ? "selected" : ""}>${c}</option>`).join("")}</select></div>${f("location", "Lokasi")}${f("date", "Tanggal", "date")}${f("time", "Jam", "time")}${f("quota_total", "Kuota", "number")}${f("description", "Deskripsi")}</div>
  <div class="acts" style="margin-top:14px"><button class="btn s" id="sv">Simpan</button><button class="btn o s" onclick="document.getElementById('form').innerHTML=''">Batal</button></div><div id="m" class="hide"></div></div>`;
  $("#sv").onclick = async () => { const b = {}; ["title", "speaker", "category", "location", "date", "time", "description"].forEach(k => b[k] = $("#f-" + k).value); b.quota_total = +$("#f-quota_total").value;
    try { await api(id ? "/events/" + id : "/events", id ? "PUT" : "POST", b); admin("event"); } catch (x) { $("#m").classList.remove("hide"); msg("#m", x.message); } };
};

const TEAM = [
  { nama: "Abdul Rosyid Umar", nim: "103042400056", peran: "", bio: "" },
  { nama: "Farel Gusviransyah", nim: "103042400005", peran: "", bio: "" },
  { nama: "Adrian Putra Ramadhan", nim: "103042680012", peran: "", bio: "" },
  { nama: "Muhammad Farhan", nim: "1304221100", peran: "", bio: "" },
];
function teamView() {
  const back = token ? (user.role === "admin" ? "admin/ringkasan" : "dashboard") : "login";
  const ini = n => n.split(" ").slice(0, 2).map(w => w[0]).join("").toUpperCase();
  root.innerHTML = `<div class="teampage"><div class="top"><div><div class="brand" style="margin:0 0 6px">CAMPUS EVENT HUB</div><h2>Tentang Tim</h2>
  <div class="mu">Kelompok 05 · IF-48-02PJJ · PJJ Teknik Informatika, Fakultas Informatika, Universitas Telkom</div></div>
  <a class="btn o s" style="text-decoration:none;display:inline-flex;align-items:center" href="#${back}">Kembali</a></div>
  <div class="card" style="margin-bottom:14px"><h3>Tentang aplikasi</h3><p class="mu">Campus Event Hub adalah sistem manajemen event dan seminar kampus untuk mata kuliah CAK3EAB3 Komputasi Awan dan Terdistribusi.
  Front-end (HTML, CSS, JavaScript) di-deploy ke Vercel (PaaS), back-end memakai Python FastAPI, dan keduanya berkomunikasi lewat HTTP.</p></div>
  <div class="team">${TEAM.map(m => `<div class="card member"><div class="avatar">${esc(ini(m.nama))}</div><h3>${esc(m.nama)}</h3><div class="mono mu">NIM ${esc(m.nim)}</div>
  ${m.peran ? `<div style="margin-top:8px"><span class="tag cat">${esc(m.peran)}</span></div>` : ""}${m.bio ? `<p class="mu">${esc(m.bio)}</p>` : ""}</div>`).join("")}</div></div>`;
}

/* ---------- Router ---------- */
async function route() {
  const [p, arg] = (location.hash.slice(1) || "").split("/");
  if (p === "tim") return teamView();
  if (!token) return p === "register" ? registerView() : loginView();
  if (["login", "register", ""].includes(p)) return go(user.role === "admin" ? "admin/ringkasan" : "dashboard");
  try {
    if (user.role === "admin") return p === "admin" ? await admin(arg || "ringkasan") : go("admin/ringkasan");
    ({ dashboard, katalog, tiket, profil, event: () => eventDetail(arg) }[p] || dashboard)();
  } catch (e) { if (/Token/.test(e.message)) { token = null; localStorage.clear(); go("login"); } else alert(e.message); }
}
window.onhashchange = route; route();
