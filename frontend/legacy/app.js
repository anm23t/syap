"use strict";

const $ = selector => document.querySelector(selector);
const dialog = $("#dialog"), filters = $("#filters"), content = $("#content");
const icons = {
  plus: "M5 12h14M12 5v14",
  user: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 7 0 0 1 16 0",
  point: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
  pin: "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
  date: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4m10-4v4M3 10h18",
  swap: "M4 8h16l-4-4M20 16H4l4 4",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
  close: "M6 6l12 12M6 18 18 6",
  sort: "M8 3v18l-4-4M16 21V3l4 4",
  arrow: "M4 12h15m-6-6 6 6-6 6",
};
const icon = name => `<svg aria-hidden="true" viewBox="0 0 24 24" class="icon"><path d="${icons[name]}"/></svg>`;
document.querySelectorAll("[data-icon]").forEach(node => node.outerHTML = icon(node.dataset.icon));
const esc = value => String(value).replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
const money = n => n ? `${n.toLocaleString("ru-RU")} ₽` : "Бесплатно";
const places = n => n + (n === 1 ? " место" : n <= 4 && n ? " места" : " мест");
const options = (max, chosen = 1) => Array.from({length:max}, (_,i) =>
  `<option value="${i+1}" ${i+1 === chosen ? "selected" : ""}>${places(i+1)}</option>`).join("");
const clock = new Intl.DateTimeFormat("ru-RU", {
  timeZone:"Asia/Vladivostok", year:"numeric", month:"2-digit", day:"2-digit",
  hour:"2-digit", minute:"2-digit", hourCycle:"h23"
});
const localTime = value => {
  const parts = clock.formatToParts(new Date(value));
  const {year,month,day,hour,minute} = Object.fromEntries(parts.map(p => [p.type,p.value]));
  return `${year}-${month}-${day}T${hour}:${minute}`;
};
const dateLabel = value => {
  const local = localTime(value);
  let day = new Date(value).toLocaleDateString("ru-RU", {timeZone:"Asia/Vladivostok", day:"numeric", month:"short"});
  if (local.slice(0,10) === localTime(Date.now()).slice(0,10)) day = "Сегодня";
  if (local.slice(0,10) === localTime(Date.now()+86400000).slice(0,10)) day = "Завтра";
  return day + ", " + local.slice(11);
};
let user = null, sort = "time", requestNumber = 0, timer;
const fields = filters.elements;
fields.seats.innerHTML = options(8);
fields.day.min = localTime(Date.now()).slice(0,10);

fields.day.oninput = () => fields.day.classList.toggle("selected", !!fields.day.value);
filters.onreset = () => fields.day.classList.remove("selected");

async function api(path, method = "GET", data) {
  const response = await fetch("/api/v1/" + path, {
    method, headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
  });
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) {
    const detail = result.detail;
    if (response.status === 401 && user) { user = null; profile(); }
    throw Error(detail || "Ошибка сервера");
  }
  return result;
}

const pages = {trips:1, bookings:1, rides:1};
let points;

async function loadLocations() {
  if (points) return;
  const {items} = await api("locations");
  if (!items.length) throw Error("Нет доступных мест встречи");
  points = items;
  const districts = [...new Set(points.map(p => p.district))];
  $("#locations").innerHTML =
    points.map(p => `<option value="${esc(p.name)}">${esc(p.address)}</option>`).join("") +
    districts.map(d => `<option value="${esc(d)}">Район</option>`).join("");
}

async function loadPage(path, key, params = new URLSearchParams()) {
  params.set("page", pages[key]);
  params.set("pageSize", 12);
  const result = await api(path + "?" + params);
  // После отмены последней поездки страница может опустеть.
  if (!result.items.length && result.meta.page > 1) {
    pages[key] = 1;
    params.set("page", 1);
    return api(path + "?" + params);
  }
  return result;
}

function pagination(element, key, {page, pageSize, total}) {
  const count = Math.ceil(total / pageSize);
  if (count < 2) return;
  const controls = document.createElement("div");
  controls.className = "pagination";
  controls.innerHTML = `<button ${page === 1 ? "disabled" : ""}>Назад</button>
    <span>${page} из ${count}</span>
    <button ${page >= count ? "disabled" : ""}>Далее</button>`;
  const change = async nextPage => {
    pages[key] = nextPage;
    await render();
    document.getElementById(element.id)?.scrollIntoView({block:"start"});
  };
  controls.firstElementChild.onclick = () => change(page - 1);
  controls.lastElementChild.onclick = () => change(page + 1);
  element.append(controls);
}

function notify(text) {
  const toast = $("#toast");
  toast.textContent = text;
  toast.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => toast.hidden = true, 3300);
}

function modal(title, body, submit) {
  dialog.innerHTML = `<div class="row"><h2 id="modal-title">${title}</h2>
    <button class="plain" id="close" aria-label="Закрыть">${icon("close")}</button></div>
    <form>${body}<p class="error" role="alert" hidden></p></form>`;
  $("#close").onclick = () => dialog.close();
  const form = dialog.querySelector("form");
  form.onsubmit = async e => {
    e.preventDefault();
    const button = form.querySelector('[type="submit"]');
    button.disabled = true;
    try {
      await submit(Object.fromEntries(new FormData(form)));
    } catch (error) {
      const area = form.querySelector(".error");
      area.textContent = error.message;
      area.hidden = false;
    } finally { button.disabled = false; }
  };
  if (!dialog.open) dialog.showModal();
}

function profile() {
  $("#profile").innerHTML = icon("user") + `<span>${user ? esc(user.name) : "Войти"}</span>`;
}
function login(register = false, next = render) {
  modal(register ? "Регистрация" : "Вход", `
    ${register ? '<label>Имя или псевдоним<input name="name" autocomplete="nickname" minlength="2" maxlength="50" required></label>' : ""}
    <label>Логин<input name="login" autocomplete="username" required pattern="[a-zA-Z0-9_]{3,32}" title="От 3 до 32 латинских букв, цифр или знаков _" placeholder="Например, traveler"></label>
    <label>Пароль<input name="password" type="password" required minlength="8" maxlength="128" placeholder="Не менее 8 символов" autocomplete="${register ? 'new' : 'current'}-password"></label>
    <button class="primary" type="submit">${register ? "Зарегистрироваться" : "Войти"}</button>
    <button id="switch" class="text" type="button">${register ? "Уже есть аккаунт" : "Создать аккаунт"}</button>`,
    async data => {
      user = await api(register ? "register" : "login", "POST", data);
      dialog.close(); profile(); next();
    });
  $("#switch").onclick = () => login(!register, next);
}

$("#profile").onclick = () => {
  if (!user) return login();
  modal("Профиль", `<p>${esc(user.name)} · @${esc(user.login)}</p>
    <button type="submit" class="primary">Выйти из аккаунта</button>`, async () => {
    await api("logout", "POST"); user = null; profile(); dialog.close(); go("search");
  });
};

function go(page) {
  if (location.hash === "#" + page) render();
  else location.hash = page;
}
const route = t => `<div class="route"><div>${esc(t.origin)}</div><div>${esc(t.destination)}</div></div>`;
async function editTrip(t) {
  if (!user) return login(false, () => editTrip(t));
  try { await loadLocations(); }
  catch (error) { notify(error.message); return; }
  const min = localTime(Date.now()+60000);
  const locked = t && t.capacity > t.available;
  const readonly = locked ? "readonly" : "";
  const pointSelect = field => `<select name="${field}" required ${locked ? "disabled" : ""}>
    <option value="">Выберите точку</option>
    ${points.map(p => `<option value="${esc(p.name)}" ${p.name === t?.[field] ? "selected" : ""}>${esc(p.name)} · ${esc(p.address)}</option>`).join("")}
    </select>`;
  modal(t ? "Изменить поездку" : "Добавить поездку", `
    <label>Откуда${pointSelect("origin")}</label>
    <label>Куда${pointSelect("destination")}</label>
    <label>Отправление по Владивостоку<input name="departure" type="datetime-local" required min="${min}" value="${t ? localTime(t.departure) : ""}" ${readonly}></label>
    <div class="pair"><label>Число мест<select name="capacity">${options(8, t?.capacity || 3)}</select></label>
      <label>Цена за место, ₽<input name="price" type="number" min="0" max="100000" required value="${t?.price ?? ""}" ${readonly}></label></div>
    ${locked ? '<p class="muted">Уже есть брони. Изменить можно только число мест.</p>' : ''}
    <button class="primary" type="submit">${t ? "Сохранить" : "Опубликовать"}</button>
    ${t ? '<button class="text danger" type="button" id="cancel">Отменить поездку</button>' : ""}`,
    async data => {
      await api(t ? "trips/"+t.id : "trips", t ? "PUT" : "POST", {
        ...data, capacity:+data.capacity, price:+data.price,
        origin:locked ? t.origin : data.origin,
        destination:locked ? t.destination : data.destination,
        departure:locked ? t.departure : data.departure + ":00+10:00"
      });
      dialog.close(); notify(t ? "Изменения сохранены" : "Поездка опубликована"); go("mine");
    });
  if (t) $("#cancel").onclick = () => cancel(t);
}

function cancel(t) {
  const booking = !!t.booking_id;
  modal(booking ? "Отменить бронь?" : "Отменить поездку?", route(t) +
    `<p>${booking ? "Места снова станут доступны другим пассажирам." : "Все брони пассажиров также будут отменены."}</p>
    <button class="primary" type="submit">Подтвердить отмену</button>`, async () => {
    await api(booking ? "bookings/"+t.booking_id : "trips/"+t.id, "DELETE");
    dialog.close(); notify(booking ? "Бронь отменена" : "Поездка отменена"); render();
  });
}

function reserve(t) {
  if (!user) return login(false, () => reserve(t));
  if (user.id === t.driver_id) return editTrip(t);
  const changing = !!t.booking_id;
  modal(changing ? "Изменить бронь" : "Забронировать места", `
    <p>${dateLabel(t.departure)} · Владивосток</p>${route(t)}
    <label>Пассажиры<select id="quantity" name="seats">${options(t.available+(t.seats || 0), t.seats || +fields.seats.value)}</select></label>
    <div class="row"><span>Итого</span><strong id="total" class="price"></strong></div>
    <button class="primary" type="submit">${changing ? "Сохранить" : "Забронировать"}</button>
    ${changing ? '<button class="text danger" type="button" id="cancel">Отменить бронь</button>' : ""}`,
    async data => {
      if (changing) await api("bookings/"+t.booking_id, "PATCH", {seats:+data.seats});
      else await api("bookings", "POST", {seats:+data.seats, trip_id:t.id});
      dialog.close(); notify(changing ? "Бронь изменена" : "Места забронированы"); go("mine");
    });
  $("#quantity").onchange = () => $("#total").textContent = money(+$("#quantity").value * t.price);
  $("#quantity").onchange();
  if (changing) $("#cancel").onclick = () => cancel(t);
}

function cards(element, trips, empty, requested = 1) {
  element.innerHTML = "";
  if (!trips.length) {
    element.innerHTML = `<div class="block empty">${empty}</div>`;
    return;
  }
  const grid = document.createElement("div");
  grid.className = "grid";
  trips.forEach(t => {
    const driver = t.driver_id === user?.id;
    const seats = t.seats || requested;
    const card = document.createElement("article");
    const initials = t.driver_name.split(/\s+/).slice(0,2).map(s => s.charAt(0)).join("").toUpperCase();
    card.className = "card";
    card.innerHTML = `<div>
      <div class="row"><span class="date-time">${icon("date")}${dateLabel(t.departure)}</span>
        <span class="tag">${icon("user")}${t.seats ? "Бронь · "+places(t.seats) : places(t.available)}</span></div>
      ${route(t)}
      <div class="driver"><span class="avatar">${esc(initials)}</span>${driver ? "Вы за рулём" : esc(t.driver_name)}</div>
      </div>
      <div class="row bottom"><div><div class="price">${money(t.price * seats)}</div>
        <small>${t.seats ? "за всю бронь" : seats === 1 ? "за место" : "за " + places(seats) + " · " + money(t.price) + " за место"}</small></div>
        <button>${driver || t.seats ? "Изменить" : "Выбрать"} ${icon("arrow")}</button></div>`;
    card.querySelector("button").onclick = () => driver ? editTrip(t) : reserve(t);
    grid.append(card);
  });
  element.append(grid);
}

function searchResults({items, meta}, filtered, seats) {
  content.innerHTML = `<div class="heading"><h2>${filtered ? "Результаты поиска" : "Ближайшие поездки"}<span class="count">${meta.total}</span></h2>
    <div class="tools">${filtered ? '<button class="text" id="reset">Сбросить</button>' : ""}
      ${icon("sort")}<select id="sort" aria-label="Сортировка"><option value="time">Сначала ранние</option><option value="price">Сначала дешёвые</option></select>
    </div></div><div id="results"></div>`;
  if (filtered) $("#reset").onclick = () => { filters.reset(); pages.trips = 1; render(); };
  $("#sort").value = sort;
  $("#sort").onchange = () => {
    sort = $("#sort").value;
    pages.trips = 1;
    render();
  };
  cards($("#results"), items,
    "<h3>Поездок пока нет</h3><p>Попробуйте другие даты или предложите свою поездку.</p>", seats);
  pagination($("#results"), "trips", meta);
}

function stats(data) {
  const s = data.summary;
  function table(title, a, b, rows) {
    return `<h3>${title}</h3><div class="block"><table><thead><tr><th>${a}</th><th>Поездки</th><th>Брони</th>${b ? "<th>Отмены броней</th>" : ""}</tr></thead>
      <tbody>${rows.map(r => `<tr><td>${b ? r.day.split("-").reverse().join(".") : esc(r.origin)+" → "+esc(r.destination)}</td><td>${r.trips}</td><td>${r.bookings}</td>${b ? "<td>"+r.cancelled+"</td>" : ""}</tr>`).join("")}</tbody></table>
      ${rows.length ? "" : '<p class="empty">Пока нет данных за этот период</p>'}</div>`;
  }
  content.innerHTML = `<div class="heading"><h2>Статистика сервиса</h2><button id="refresh" class="outline">Обновить</button></div>
    <div class="grid">${[["Опубликовано поездок",s.trips],["Создано броней",s.bookings],["Отменено броней",s.cancelled]].map(([label,n]) =>
      `<div class="block metric">${label}<strong>${n}</strong></div>`).join("")}</div>
    <p class="muted" style="margin-top:16px">Итоги за всё время. Данные обновляются каждую минуту.</p>
    ${table("Популярные маршруты","Маршрут",false,data.routes)}
    ${table("Последние 7 дней","Дата",true,data.daily)}`;
  $("#refresh").onclick = render;
}

async function render() {
  const n = ++requestNumber;
  const page = ["#mine","#stats"].includes(location.hash) ? location.hash : "#search";
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("active", a.hash === page));
  $("#explore").hidden = page !== "#search";
  content.innerHTML = '<p class="muted" role="status">Загрузка…</p>';
  try {
    if (page === "#mine") {
      if (!user) {
        content.innerHTML = '<div class="block empty"><h2>Мои поездки</h2><p>Войдите, чтобы увидеть свои поездки и брони.</p><button id="enter" class="primary">Войти</button></div>';
        $("#enter").onclick = () => login();
        return;
      }
      const [rides, bookings] = await Promise.all([loadPage("me/trips", "rides"), loadPage("bookings", "bookings")]);
      if (n !== requestNumber) return;
      content.innerHTML = '<h2>Мои поездки</h2><h3>Я пассажир</h3><div id="bookings"></div><h3>Я водитель</h3><div id="rides"></div>';
      cards($("#bookings"), bookings.items, '<a href="#search" class="text">Найти поездку →</a>');
      pagination($("#bookings"), "bookings", bookings.meta);
      cards($("#rides"), rides.items, '<button id="offer" class="text">Добавить поездку →</button>');
      pagination($("#rides"), "rides", rides.meta);
      if ($("#offer")) $("#offer").onclick = () => editTrip();
    } else if (page === "#stats") {
      const data = await api("analytics");
      if (n === requestNumber) stats(data);
    } else {
      const params = new URLSearchParams(new FormData(filters));
      for (const [k,v] of [...params]) if (!v || (k === "seats" && v === "1")) params.delete(k);
      const filtered = !!params.size;
      const seats = Number(params.get("seats") || 1);
      if (sort === "price") params.set("sort", "price");
      const [trips] = await Promise.all([loadPage("trips", "trips", params), loadLocations()]);
      if (n === requestNumber) searchResults(trips, filtered, seats);
    }
  } catch (error) {
    if (n !== requestNumber) return;
    content.innerHTML = `<div class="block empty"><p>${esc(error.message)}</p><button id="retry" class="primary">Повторить</button></div>`;
    $("#retry").onclick = render;
  }
}

$("#publish").onclick = () => editTrip();
$("#swap").onclick = () => {
  const {origin,destination} = fields;
  [origin.value, destination.value] = [destination.value, origin.value];
};
filters.onsubmit = e => { e.preventDefault(); pages.trips = 1; render(); };
window.addEventListener("hashchange", render);
api("me").then(result => user=result).catch(() => notify("Сервис временно недоступен"))
  .finally(() => { profile(); render(); });
