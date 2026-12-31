import { PhoneNav, PhoneHome, PhoneHeader, PhoneProfile, Install, NetworkStatus } from "./Phone";
import React, { useState as state, useEffect as effect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Link, useLocation } from "react-router-dom";
import axios from "axios";
import {
  HeartPulse,
  Mail,
  LockKeyhole,
  ArrowRight,
  Globe,
  ShieldCheck,
  LayoutDashboard,
  Droplet,
  ClipboardList,
  Users,
  LogOut,
  MapPin,
  Activity,
  Bell,
  ChartColumn,
  Settings,
  CalendarDays,
  Eye,
  EyeOff,
  FileDown,
} from "lucide-react";
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  BarChart,
  Bar,
} from "recharts";
import "leaflet/dist/leaflet.css";
import "@fontsource-variable/inter";
import "./style.css";
import art from "./art.svg";
import { km, filterRows } from "./utils";
const groups = "A+ A- B+ B- AB+ AB- O+ O-".split(" "),
  components = [
    "Whole Blood",
    "Packed Red Blood Cells",
    "Platelets",
    "Plasma",
    "Cryoprecipitate",
  ];
const demo = import.meta.env.VITE_PUBLIC_DEMO === "true";
const roles = {
  patient: "Patient / Caregiver",
  donor: "Blood donor",
  hospital: "Hospital",
  bank: "Blood bank",
  admin: "Administrator",
};
const tamil = {
  "Sign in": "உள்நுழை",
  "Create account": "கணக்கு உருவாக்கு",
  "Welcome back": "மீண்டும் வருக",
  "Email address": "மின்னஞ்சல்",
  Password: "கடவுச்சொல்",
  Overview: "முகப்பு",
  Requests: "கோரிக்கைகள்",
  "Blood search": "இரத்த தேடல்",
  Inventory: "கையிருப்பு",
  Appointments: "சந்திப்புகள்",
  Forecast: "தேவை கணிப்பு",
  Accounts: "கணக்குகள்",
  "Audit log": "செயல் பதிவு",
  Settings: "அமைப்புகள்",
  "Sign out": "வெளியேறு",
  Alerts: "அறிவிப்புகள்",
  "Blood group": "இரத்த வகை",
  Component: "கூறு",
  Name: "பெயர்",
  Availability: "கிடைக்கும் நிலை",
  "Submit request": "கோரிக்கை அனுப்பு",
  Accept: "ஏற்கவும்",
  Decline: "மறுக்கவும்",
  Hospital: "மருத்துவமனை",
  "Blood donor": "இரத்த தானம் செய்பவர்",
  "Patient / Caregiver": "நோயாளி / பராமரிப்பாளர்",
  "Blood bank": "இரத்த வங்கி",
  "Use my location": "என் இருப்பிடம்",
  "Save preferences": "சேமி",
  Units: "அலகுகள்",
  "Required by": "தேவைப்படும் நேரம்",
  "New request": "புதிய கோரிக்கை",
  "No records yet": "பதிவுகள் இல்லை",
};
let ta = localStorage.ta === "yes";
const t = (x) => (ta ? tamil[x] || x : x),
  date = (x) => (x ? new Date(x * 1000).toLocaleString() : "—"),
  short = (x) => x?.slice(0, 8),
  now = () => Date.now() / 1000;
const bridge = (data) =>
  window.ReactNativeWebView?.postMessage(JSON.stringify(data));
let tokens = {};
function store(data) {
  tokens = data;
  bridge({ tokens: data });
}
const api = axios.create({ baseURL: "/api", timeout: 30000 });
api.interceptors.request.use((c) => {
  if (tokens.access) c.headers.Authorization = "Bearer " + tokens.access;
  return c;
});
let refreshing;
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    if (
      e.response?.status === 401 &&
      tokens.refresh &&
      !e.config.url.startsWith("/auth") &&
      !e.config.retry
    ) {
      refreshing ??= api
        .post("/auth/refresh", { refresh: tokens.refresh })
        .then((r) => store(r.data))
        .finally(() => (refreshing = null));
      await refreshing;
      return api({ ...e.config, retry: true });
    }
    throw e;
  },
);
function Logo() {
  return (
    <strong className="logo">
      <i>
        <HeartPulse size={27} />
      </i>
      Life<span>Link</span>
    </strong>
  );
}
function Language() {
  return (
    <button
      className="light"
      onClick={() => {
        ta = !ta;
        localStorage.ta = ta ? "yes" : "no";
        window.dispatchEvent(new Event("language"));
      }}
    >
      <Globe />
      {ta ? "English" : "தமிழ்"}
    </button>
  );
}
function Field({ name, title, type = "text", options, icon: Icon, ...rest }) {
  const [show, toggle] = state(false);
  return (
    <label>
      {t(title)}
      <div className="field">
        {Icon && <Icon />}
        {options ? (
          <select name={name} required {...rest}>
            {options.map((x) => (
              <option key={x.id || x} value={x.id || x}>
                {t(x.name || x)}
              </option>
            ))}
          </select>
        ) : (
          <input name={name} required type={show ? "text" : type} {...rest} />
        )}
        {type === "password" && (
          <button
            type="button"
            className="eye"
            aria-label="Toggle password"
            onClick={() => toggle(!show)}
          >
            {show ? <EyeOff /> : <Eye />}
          </button>
        )}
      </div>
    </label>
  );
}
function Blood({ group, component, only = false }) {
  return (
    <>
      <Field
        name="group"
        title="Blood group"
        options={groups}
        defaultValue={group}
      />
      {!only && (
        <Field
          name="component"
          title="Component"
          options={components}
          defaultValue={component}
        />
      )}
    </>
  );
}
function Position({ user = {}, required = true, update }) {
  const [pos, set] = state(user);
  effect(() => {
    window.gps = (p) => {
      set(p);
      update?.(p);
    };
    return () => delete window.gps;
  }, [update]);
  function locate() {
    if (demo) return window.gps({ lat: 13.08, lon: 80.27 });
    if (window.ReactNativeWebView) return bridge({ gps: true });
    navigator.geolocation.getCurrentPosition(
      (p) => window.gps({ lat: p.coords.latitude, lon: p.coords.longitude }),
      () => alert("Location unavailable. Enter coordinates manually."),
    );
  }
  return (
    <>
      <button type="button" className="light" onClick={locate}>
        <MapPin />
        {demo ? "Use sample location" : t("Use my location")}
      </button>
      <div className="pair">
        {["lat", "lon"].map((k, i) => (
          <Field
            key={k}
            type="number"
            step="any"
            title={i ? "Longitude" : "Latitude"}
            name={k}
            value={pos[k] ?? ""}
            required={required}
            onChange={(e) => {
              let p = { ...pos, [k]: e.target.value };
              set(p);
              update?.(p);
            }}
          />
        ))}
      </div>
    </>
  );
}
function Preferences({ user = {} }) {
  const [opt, set] = state(!!user.consent);
  return (
    <>
      <Blood only group={user.group} />
      <label>
        <input
          type="checkbox"
          name="consent"
          checked={opt}
          onChange={(e) => set(e.target.checked)}
        />{" "}
        Share my location privately for matching and receive alerts
      </label>
      {opt && (
        <>
          <Position user={user} />
          {!demo && (
            <label>
              <input
                type="checkbox"
                name="push"
                defaultChecked={!!user.topic}
              />{" "}
              Enable optional private ntfy channel
            </label>
          )}
          {user.topic && (
            <p style={{ overflowWrap: "anywhere" }}>
              Private topic for your authorized ntfy server: {user.topic}
            </p>
          )}
          <Field
            name="limit"
            title="Maximum alerts per day"
            type="number"
            min="1"
            max="5"
            defaultValue={user.limit || 2}
          />
          <label>
            <input
              name="available"
              type="checkbox"
              defaultChecked={user.available}
            />{" "}
            Available for invitations
          </label>
        </>
      )}
    </>
  );
}
function values(form) {
  let d = Object.fromEntries(new FormData(form));
  for (let k of ["due", "expires", "collected"])
    if (d[k]) d[k] = Math.floor(Date.parse(d[k]) / 1000);
  return d;
}
function DemoAccess({ run, busy }) {
  const icons = {
    patient: HeartPulse,
    donor: Droplet,
    hospital: ClipboardList,
    bank: Activity,
    admin: ShieldCheck,
  };
  return (
    <main className="access">
      <header>
        <Logo />
        <Language />
      </header>
      <div className="intro">
        <section>
          <div className="kicker">
            <Activity /> Interactive demo
          </div>
          <h1>
            One request.
            <br />
            <em>Five roles.</em>
          </h1>
          <p>
            Follow two units of O+ plasma from a sample request to hospital
            receipt.
          </p>
          <img src={art} alt="" />
        </section>
        <div className="card chooser">
          <h2>{ta ? "பாத்திரத்தைத் தேர்வு செய்க" : "Choose a dashboard"}</h2>
          <p>
            Simulation only. Use fictional data. Your browser shares one case
            across all five roles for up to two hours.
          </p>
          {Object.entries(roles).map(([role, name]) => {
            const Icon = icons[role];
            return (
              <button
                className="light"
                disabled={busy}
                key={role}
                onClick={() =>
                  run(async () => {
                    const r = await api.post("/demo", { role });
                    store(r.data);
                    location.hash = "/Overview";
                  })
                }
              >
                <Icon />
                {t(name)}
                <ArrowRight />
              </button>
            );
          })}
          <details>
            <summary>How to try the emergency workflow</summary>
            <p>
              Start with Hospital → Requests. Verify the sample as Emergency.
              Switch to Blood bank and reserve DEMO-01. As Donor, accept a visit
              before the deadline.
            </p>
            <p>
              In Blood bank → Appointments, simulate screening, record DEMO-02
              as O+ Plasma with past collection and future expiry, then record
              testing, processing and clearance. Reserve it under Requests.
              Issue both labels under Inventory. Confirm each in Hospital →
              Requests. Check the final status as Patient and review the
              Administrator audit log.
            </p>
          </details>
        </div>
      </div>
      <Install ta={ta} />
    </main>
  );
}
function Access({ run, busy }) {
  const [reg, set] = state(false),
    [role, choose] = state("patient");
  return (
    <main className="access">
      <header>
        <Logo />
        <Language />
      </header>
      <div className="intro">
        <section>
          <div className="kicker">
            <Activity /> Blood coordination network
          </div>
          <h1>
            {ta ? "இரத்த தானம்" : "Connecting care,"}
            <br />
            <em>{ta ? "உயிர் காப்போம்." : "saving lives."}</em>
          </h1>
          <p>
            Find confirmed blood stock, coordinate urgent requests and connect
            with nearby donors.
          </p>
          <img src={art} alt="A heart connected to a blood bag" />
        </section>
        <form
          className="card sign"
          onSubmit={(e) => {
            e.preventDefault();
            run(async () => {
              const r = await api.post(
                "/auth/" + (reg ? "register" : "login"),
                values(e.target),
              );
              if (r.data.pending) {
                set(false);
                return "Submitted for administrator verification";
              }
              store(r.data);
            });
          }}
        >
          <h2>{t(reg ? "Create account" : "Welcome back")}</h2>
          <p>
            {reg
              ? "Choose your role to join LifeLink."
              : "Sign in to your LifeLink account."}
          </p>
          {reg && (
            <>
              <Field
                title="Account type"
                name="role"
                options={Object.keys(roles)
                  .slice(0, 4)
                  .map((id) => ({ id, name: roles[id] }))}
                value={role}
                onChange={(e) => choose(e.target.value)}
              />
              <Field
                title="Name"
                name="name"
                placeholder="Your name or organization"
              />
              {role === "donor" && <Preferences />}
              {["bank", "hospital"].includes(role) && (
                <>
                  <Field name="city" title="State, district and address" />
                  <Field name="phone" title="Public coordination phone" />
                  <Field
                    name="document"
                    title="Registration document reference"
                  />
                  <Position />
                </>
              )}
            </>
          )}
          <Field
            type="email"
            autoComplete="username"
            autoCapitalize="none"
            title="Email address"
            name="email"
            placeholder="you@example.com"
            icon={Mail}
          />
          <Field
            type="password"
            name="password"
            title="Password"
            icon={LockKeyhole}
            autoComplete={reg ? "new-password" : "current-password"}
            minLength={10}
            placeholder={reg ? "At least 10 characters" : "Enter your password"}
          />
          <button disabled={busy}>
            {busy ? "Please wait…" : t(reg ? "Create account" : "Sign in")}
            <ArrowRight />
          </button>
          <div className="toggle">
            {reg ? "Already registered?" : "New to LifeLink?"}{" "}
            <button type="button" className="link" onClick={() => set(!reg)}>
              {t(reg ? "Sign in" : "Create account")}
            </button>
          </div>
        </form>
      </div>
      <Install ta={ta} />
      <footer>
        <ShieldCheck />
        Academic system · For emergencies, contact your hospital immediately.
      </footer>
    </main>
  );
}
function Table({ data, fields, actions }) {
  if (!data.length) return <p className="empty">{t("No records yet")}</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {Object.keys(fields).map((k) => (
              <th key={k}>{t(k)}</th>
            ))}
            {actions && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {data.map((x, i) => (
            <tr key={x.id || i}>
              {Object.entries(fields).map(([k, f]) => (
                <td key={k} data-label={t(k)}>
                  {typeof f === "function" ? f(x) : x[f]}
                </td>
              ))}
              {actions && (
                <td>
                  <div className="row">{actions(x)}</div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Export({ rows }) {
  return (
    <div className="row">
      <button className="light" onClick={() => window.print()}>
        Print / PDF
      </button>
      <button
        className="light"
        disabled={!rows.length}
        onClick={() => {
          let a = document.createElement("a");
          a.download = "LifeLink.csv";
          a.href = URL.createObjectURL(
            new Blob(
              [
                [Object.keys(rows[0]), ...rows.map(Object.values)]
                  .map((row) =>
                    row
                      .map(
                        (v) =>
                          '"' +
                          String(v)
                            .replace(/^[\s=+@-]/, "'$&")
                            .replaceAll('"', '""') +
                          '"',
                      )
                      .join(","),
                  )
                  .join("\n"),
              ],
              { type: "text/csv" },
            ),
          );
          a.click();
          URL.revokeObjectURL(a.href);
        }}
      >
        <FileDown />
        CSV
      </button>
    </div>
  );
}
const kind = { Group: "group", Component: "component" };
function Search({ data, org }) {
  const [q, set] = state({}),
    [pos, update] = state({});
  const items = filterRows(data.stock, org, q, pos);
  return (
    <>
      <div className="card">
        <h2>Find confirmed stock</h2>
        <div className="gridform">
          {["group", "component", "city"].map((k, i) => (
            <Field
              key={k}
              title={["Blood group", "Component", "State, district or bank"][i]}
              options={i === 2 ? null : ["All", ...(i ? components : groups)]}
              onChange={(e) => set({ ...q, [k]: e.target.value })}
            />
          ))}
        </div>
        <details>
          <summary>Sort by distance</summary>
          <Position required={false} update={update} />
        </details>
        <Table
          data={items}
          fields={{
            "Blood bank": (x) => org(x.bank).name,
            Location: (x) => org(x.bank).city,
            Distance: (x) =>
              x.distance != null ? x.distance.toFixed(1) + " km" : "—",
            ...kind,
            Confirmed: "quantity",
            "Stale units": "stale",
            "Last confirmation": (x) => date(x.confirmed),
            Contact: (x) => {
              const phone = org(x.bank).phone;
              return phone && /^[+0-9() -]+$/.test(phone) ? (
                <a href={"tel:" + phone.replace(/[^+0-9]/g, "")}>{phone}</a>
              ) : (
                phone
              );
            },
          }}
        />
        <p>
          Source: verified bank entries. Stale units are excluded. Contact the
          bank before travel.
        </p>
      </div>
      <div className="card">
        <h2>Verified locations</h2>
        {data.orgs.length ? (
          <MapContainer
            center={[data.orgs[0].lat, data.orgs[0].lon]}
            zoom={10}
            style={{ height: 320 }}
          >
            <TileLayer
              attribution="© OpenStreetMap contributors"
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {data.orgs.map((o) => (
              <CircleMarker
                key={o.id}
                center={[o.lat, o.lon]}
                radius={10}
                pathOptions={{
                  color: o.role === "hospital" ? "#177e85" : "#dc193f",
                }}
              >
                <Popup>
                  {o.name} · {o.phone}
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        ) : (
          <p>No verified locations yet.</p>
        )}
      </div>
    </>
  );
}
function UnitForm({ alert, submit }) {
  return (
    <form
      className="gridform"
      onSubmit={submit(alert ? "collect" : "stock", alert?.id)}
    >
      <Field name="code" title="Unit label" />
      <Blood group={alert?.group} component={alert?.component} />
      <Field name="collected" title="Collected" type="datetime-local" />
      <Field name="expires" type="datetime-local" title="Expiry" />
      <label>
        <input type="checkbox" required />{" "}
        {alert
          ? "Collection recorded for quarantine"
          : "Previously tested and cleared by authorized staff"}
      </label>
      <button>{alert ? "Record collection" : "Add confirmed stock"}</button>
    </form>
  );
}
function Chart({ data, axis, keys, bar = false }) {
  const Graph = bar ? BarChart : LineChart,
    Series = bar ? Bar : Line;
  return (
    <ResponsiveContainer width="100%" height={250}>
      <Graph data={data}>
        <CartesianGrid stroke="#eee" />
        <XAxis dataKey={axis} />
        <YAxis />
        <Tooltip />
        <Legend />
        {keys.map((k, i) => (
          <Series
            key={k}
            dataKey={k}
            fill={i ? "#10968f" : "#df2042"}
            stroke={i ? "#10968f" : "#df2042"}
            strokeWidth={2}
          />
        ))}
      </Graph>
    </ResponsiveContainer>
  );
}
function Forecast({ reports, act }) {
  return (
    <>
      <div className="card">
        <h2>Demand planning</h2>
        {demo ? (
          <>
            <p>Evaluate the models using fictional O+ plasma history.</p>
            <button
              onClick={() =>
                act("forecast", { group: "O+", component: "Plasma" })
              }
            >
              Run sample forecast
            </button>
          </>
        ) : (
          <>
            <p>
              Upload authorized daily CSV with
              date,demand,inventory,shortage,expiring. At least 42 consecutive
              days, ending within 30 days. Planning only.
            </p>
            <form
              className="gridform"
              onSubmit={async (e) => {
                e.preventDefault();
                let d = values(e.target);
                d.csv = await d.csv.text();
                act("forecast", d);
              }}
            >
              <Blood />
              <Field
                type="file"
                accept=".csv"
                name="csv"
                title="Daily history"
              />
              <button>Evaluate models</button>
            </form>
          </>
        )}
      </div>
      {!reports.length && <p>Insufficient Historical Data.</p>}
      {[...reports]
        .sort((a, b) => b.created - a.created)
        .map(({ id, group, component, result: r, created }) => (
          <div key={id} className="card">
            <h2>
              {group} · {component}
            </h2>
            <p>
              {date(created)} · {r.message || r.best}
            </p>
            {r.future && (
              <>
                <Table
                  data={r.future.filter((v) => [1, 7, 30].includes(v.day))}
                  fields={{
                    Days: "day",
                    Demand: "demand",
                    "Projected stock": "remaining",
                    "Replenishment needed": "shortfall",
                  }}
                />
                <Chart
                  data={r.future}
                  axis="day"
                  keys={["demand", "shortfall"]}
                  bar
                />
                <h3>Historical evaluation</h3>
                <Chart
                  data={r.history}
                  axis="date"
                  keys={["actual", "predicted"]}
                />
                <Table
                  data={Object.entries(r.scores).map(([name, v]) => ({
                    name,
                    ...v,
                  }))}
                  fields={{
                    Model: "name",
                    MAE: (x) => x.MAE.toFixed(2),
                    RMSE: (x) => x.RMSE.toFixed(2),
                  }}
                />
              </>
            )}
          </div>
        ))}
    </>
  );
}
function Dashboard({ data, act, live }) {
  const { me, units, cases, alerts, accounts, events, orgs, stock, reports } =
    data;
  const { role, id } = me,
    bank = role === "bank",
    hospital = role === "hospital",
    donor = role === "donor",
    admin = role === "admin";
  const org = (i) => orgs.find((x) => x.id === i) || { name: "Unavailable" };
  const nav = {
    Overview: LayoutDashboard,
    "Blood search": MapPin,
    ...(!admin && !donor && { Requests: ClipboardList }),
    ...(bank && {
      Inventory: Droplet,
      Appointments: CalendarDays,
      Forecast: ChartColumn,
    }),
    ...(donor && { Alerts: Bell }),
    ...(admin && { Accounts: Users }),
    ...((admin || bank || hospital) && { "Audit log": Activity }),
    Settings,
  };
  const path = useLocation().pathname.slice(1).replaceAll("%20", " ");
  const page = Object.hasOwn(nav, path) ? path : "Overview";
  const submit =
    (action, id = "") =>
    (e) => {
      e.preventDefault();
      act(action, { id, ...values(e.currentTarget) });
    };
  const btn = (label, action, x, extra = {}) => (
    <button
      key={extra.unit || action + x.id}
      onClick={() => {
        if (confirm(label + "?")) act(action, { id: x.id, ...extra });
      }}
    >
      {t(label)}
    </button>
  );
  const active = (x) =>
    !["Cancelled", "Fulfilled", "Rejected", "Expired"].includes(x.status);
  const available = units.filter(
    (x) => x.status === "Available" && x.expires > now(),
  );
  const hospitals = orgs.filter((o) => o.role === "hospital");
  const pending = alerts.filter((a) => a.status === "Invited");
  const counts = groups.map((group) => ({
    group,
    units: stock
      .filter((x) => x.group === group && (!bank || x.bank === id))
      .reduce((a, b) => a + b.quantity, 0),
  }));
  const requests = (
    <div className="card">
      <div className="row">
        <h2>Request tracker</h2>
        <Export rows={cases} />
      </div>
      {cases
        .slice()
        .sort((a, b) => b.created - a.created)
        .map((c) => (
          <article key={c.id}>
            <div className="row">
              <h3>
                {c.group} · {c.component} × {c.count}
              </h3>
              <span className="chip">{c.status}</span>
            </div>
            <p>
              #{short(c.id)} {c.ref} · {org(c.hospital).name}{" "}
              {org(c.hospital).phone} · {c.priority} · Due {date(c.due)}
            </p>
            <p>
              {c.reserved} reserved · {c.issued} in transit · {c.received}{" "}
              received · {c.nearby} nearby units{" "}
              {c.radius ? " · Search " + c.radius + " km" : ""}
            </p>
            {active(c) && (
              <div className="row">
                {hospital && c.status === "Submitted" && (
                  <>
                    <form className="row" onSubmit={submit("verify", c.id)}>
                      <Field
                        name="priority"
                        title="Hospital priority"
                        options={["Routine", "Urgent", "Emergency"]}
                      />
                      <button>Verify & search</button>
                    </form>
                    {btn("Reject", "reject", c)}
                  </>
                )}
                {!admin && !bank && !c.issued
                  ? btn("Cancel request", "cancel", c)
                  : null}
                {bank && c.needed > 0 && (
                  <>
                    {available
                      .filter(
                        (b) =>
                          b.group === c.group && b.component === c.component,
                      )
                      .map((b) =>
                        btn("Reserve " + b.code, "reserve", c, { unit: b.id }),
                      )}
                    {btn("Decline stock request", "declineStock", c)}
                  </>
                )}
                {hospital &&
                  units
                    .filter((b) => b.case === c.id && b.status === "Issued")
                    .map((b) =>
                      btn("Confirm receipt of " + b.code, "receive", b),
                    )}
              </div>
            )}
          </article>
        ))}
      {!cases.length && <p>No requests yet.</p>}
    </div>
  );
  const invitations = (
    <div className="card">
      <h2>{donor ? "Invitations & donation history" : "Donation visits"}</h2>
      <p>
        Recruitment only. Eligibility and release require professional review.
      </p>
      {!alerts.length && <p>No invitations yet.</p>}
      {alerts.map((a) => (
        <article key={a.id}>
          <div className="row">
            <h3>
              {a.group} · {a.component} · #{short(a.id)}
            </h3>
            <span className="chip">{a.status}</span>
          </div>
          <p>
            {org(a.bank).name} · {org(a.bank).city} · {org(a.bank).phone}
          </p>
          {a.appointment && (
            <p>
              Visit record: {date(a.appointment)} · Reference {short(a.id)}.
              Confirm with the approved centre by phone.
            </p>
          )}
          {donor && a.status === "Invited" && (
            <>
              <p>Choose a visit before {date(a.due)}</p>
              <form className="row" onSubmit={submit("accept", a.id)}>
                <Field name="due" type="datetime-local" title="Appointment" />
                <button>{t("Accept")}</button>
              </form>
              {btn("Decline", "decline", a)}
            </>
          )}
          {donor && a.status === "Accepted" && btn("Withdraw", "withdraw", a)}
          {bank && (
            <>
              {a.status === "Screened" && (
                <UnitForm alert={a} submit={submit} />
              )}
              <div className="row">
                {Object.entries({
                  Accepted: ["Screening passed", "screen"],
                  Collected: ["Testing passed", "test"],
                  Tested: ["Processing complete", "process"],
                  Processed: ["Approve release to stock", "clear"],
                }).map(([k, v]) => a.status === k && btn(...v, a))}
                {[
                  "Accepted",
                  "Screened",
                  "Collected",
                  "Tested",
                  "Processed",
                ].includes(a.status) && btn("Defer / failed review", "fail", a)}
              </div>
            </>
          )}
        </article>
      ))}
    </div>
  );
  return (
    <div className="workspace">
      <PhoneNav
        role={role}
        nav={nav}
        page={page}
        ta={ta}
        t={t}
        logout={() => act("logout")}
        count={pending.length}
      />
      <aside>
        <Logo />
        <nav>
          {Object.entries(nav).map(([name, Icon]) => (
            <Link
              key={name}
              className={page === name ? "selected" : ""}
              to={"/" + name}
            >
              <Icon />
              {t(name)}
              {name === "Alerts" && pending.length > 0 && (
                <b>{pending.length}</b>
              )}
            </Link>
          ))}
        </nav>
        <button className="light" onClick={() => act("logout")}>
          <LogOut />
          {t("Sign out")}
        </button>
      </aside>
      <main className="content">
        <PhoneHeader />
        {demo && (
          <button className="demoSwitch" onClick={() => act("logout")}>
            <Users /> {ta ? "பாத்திரத்தை மாற்று" : "Switch role"} · Demo only
          </button>
        )}
        <header>
          <div>
            <small>
              {t(roles[role])} · {me.name}
            </small>
            <h2>{t(page)}</h2>
          </div>
          <div className="row">
            <small>{live ? "● Connected" : "Reconnecting…"}</small>
            <Language />
          </div>
        </header>
        <p className="notice">
          {ta
            ? "அவசர உதவிக்கு மருத்துவமனையை நேரடியாக அணுகவும்."
            : "Demo only · In an emergency, call your hospital now."}
        </p>
        {page === "Overview" && (
          <>
            <PhoneHome data={data} nav={nav} ta={ta} t={t} />
            <div className="desktopOverview">
              <div className="metrics">
                {Object.entries({
                  "Confirmed units": counts.reduce((a, x) => a + x.units, 0),
                  "Verified banks": orgs.filter((o) => o.role === "bank")
                    .length,
                  ...(donor
                    ? { "New invitations": pending.length }
                    : admin
                      ? {
                          "Pending reviews": accounts.filter((x) => !x.verified)
                            .length,
                        }
                      : { "Active requests": cases.filter(active).length }),
                }).map(([k, v]) => (
                  <div className="card" key={k}>
                    {k}
                    <h2>{v}</h2>
                  </div>
                ))}
              </div>
              <div className="card">
                <h2>{bank ? "Your inventory" : "Network inventory"}</h2>
                {counts.some((x) => x.units) ? (
                  <Chart data={counts} keys={["units"]} axis="group" bar />
                ) : (
                  <p>No confirmed stock reported.</p>
                )}
              </div>
              {bank && (
                <div className="notice">
                  Low stock (under 3 across components):{" "}
                  {counts
                    .filter((x) => x.units < 3)
                    .map((x) => x.group)
                    .join(", ") || "None"}{" "}
                  · {available.filter((x) => x.expires - now() < 172800).length}{" "}
                  expiring within 48 hours
                </div>
              )}
              {donor ? (
                invitations
              ) : admin ? (
                <Link to="/Accounts">Review institutions →</Link>
              ) : (
                requests
              )}
            </div>
          </>
        )}
        {page === "Blood search" && <Search data={data} org={org} />}
        {page === "Requests" && (
          <>
            {!bank && (
              <details className="card newCase" open={!hospital}>
                <summary>{t("New request")}</summary>
                {hospitals.length ? (
                  <form className="gridform" onSubmit={submit("request")}>
                    {!hospital && (
                      <Field
                        name="hospital"
                        title="Hospital"
                        options={hospitals}
                      />
                    )}
                    <Field
                      name="ref"
                      title="Private case reference"
                      placeholder="No patient names"
                    />
                    <Blood />
                    <Field
                      type="number"
                      title="Units"
                      name="count"
                      min="1"
                      max="100"
                    />
                    <Field
                      type="datetime-local"
                      name="due"
                      title="Required by"
                    />
                    <button>{t("Submit request")}</button>
                  </form>
                ) : (
                  <p>Waiting for a verified hospital.</p>
                )}
              </details>
            )}
            {requests}
          </>
        )}
        {page === "Inventory" && (
          <>
            <div className="card">
              <h2>Record cleared stock</h2>
              <UnitForm submit={submit} />
            </div>
            <div className="card">
              <Export rows={units} />
              <Table
                data={units}
                fields={{
                  Label: "code",
                  ...kind,
                  Status: "status",
                  Expires: (x) => date(x.expires),
                  Request: (x) => short(x.case),
                  Until: (x) => date(x.until),
                }}
                actions={(b) => (
                  <>
                    {b.status === "Available" && btn("Reconfirm", "confirm", b)}
                    {["Reserved", "Available"].includes(b.status) &&
                      btn("Quarantine", "quarantine", b)}
                    {b.status === "Reserved" && (
                      <>
                        {btn("Approve & issue", "issue", b)}
                        {btn("Cancel hold", "unreserve", b)}
                      </>
                    )}
                  </>
                )}
              />
            </div>
          </>
        )}
        {["Appointments", "Alerts"].includes(page) && invitations}
        {page === "Forecast" && <Forecast reports={reports} act={act} />}
        {page === "Accounts" && (
          <div className="card">
            <p>
              {accounts.length} accounts ·{" "}
              {accounts.filter((x) => x.role === "donor").length} donors ·{" "}
              {hospitals.length} verified hospitals ·{" "}
              {cases.filter(active).length} active cases ·{" "}
              {cases.filter((x) => x.status === "Fulfilled").length} fulfilled
            </p>
            <Table
              data={accounts}
              fields={{
                Name: "name",
                Role: "role",
                Address: "city",
                Phone: "phone",
                Document: "document",
                Status: (x) =>
                  !x.active ? "Disabled" : x.verified ? "Verified" : "Pending",
              }}
              actions={(x) =>
                x.role !== "admin" && (
                  <>
                    {!x.verified && btn("Verify institution", "approve", x)}
                    {x.active
                      ? btn("Suspend", "suspend", x)
                      : btn("Restore", "restore", x)}
                  </>
                )
              }
            />
          </div>
        )}
        {page === "Accounts" && requests}
        {page === "Audit log" && (
          <div className="card">
            <Export rows={events} />
            <Table
              data={events}
              fields={{
                Time: (x) => date(x.created),
                Action: "action",
                Actor: (x) => short(x.actor),
                Record: (x) => short(x.target),
              }}
            />
          </div>
        )}
        {page === "Settings" && (
          <div className="card">
            <PhoneProfile me={me} nav={nav} t={t} />
            <h2 className="profileName">{me.name}</h2>
            {donor && (
              <form onSubmit={submit("preferences")}>
                <Preferences user={me} />
                <button>{t("Save preferences")}</button>
              </form>
            )}
            {!demo && me.staff && (
              <>
                <h3>Organization staff</h3>
                <form className="gridform" onSubmit={submit("inviteStaff")}>
                  <Field name="name" title="Staff name" />
                  <Field type="email" name="email" title="Email address" />
                  <Field
                    name="password"
                    type="password"
                    title="Initial password (12+)"
                    minLength={12}
                  />
                  <button>Add authorized staff</button>
                </form>
                <Table
                  data={me.staff}
                  fields={{ Name: "name" }}
                  actions={(x) => btn("Revoke access", "removeStaff", x)}
                />
              </>
            )}
            {!demo && (
              <form className="gridform" onSubmit={submit("changePassword")}>
                <Field
                  type="password"
                  name="password"
                  title="Current password"
                />
                <Field
                  type="password"
                  name="newPassword"
                  title="New password"
                  minLength={10}
                />
                <button>Change password & sign out</button>
              </form>
            )}
            {!demo &&
              (donor || role === "patient") &&
              btn("Delete account", "delete", me)}
          </div>
        )}
      </main>
    </div>
  );
}
function App() {
  const [data, set] = state(null),
    [msg, say] = state(""),
    [busy, wait] = state(false),
    [live, connect] = state(false),
    [, render] = state(0);
  const seen = useRef(new Set());
  async function refresh() {
    const r = await api.get("/dashboard");
    if (!tokens.access) return;
    for (let a of r.data.alerts)
      if (
        a.status === "Invited" &&
        r.data.me.role === "donor" &&
        !seen.current.has(a.id)
      ) {
        seen.current.add(a.id);
        say("New donor invitation");
        bridge({ alert: true });
      }
    set(r.data);
  }
  async function run(fn) {
    if (busy) return;
    wait(true);
    say("");
    try {
      const message = await fn();
      if (tokens.access) await refresh();
      else set(null);
      if (message) say(message);
    } catch (e) {
      if (e.response?.status === 401) {
        store({});
        set(null);
      }
      const d = e.response?.data?.detail;
      say(
        typeof d === "string"
          ? d
          : d
            ? "Check your form entries"
            : "Connection unavailable. Retry shortly.",
      );
    } finally {
      wait(false);
    }
  }
  function act(a, d = {}) {
    run(async () => {
      await api.post("/actions/" + a, d);
      if (["delete", "logout", "changePassword"].includes(a)) {
        store({});
        location.hash = "";
      }
      return "Changes saved";
    });
  }
  effect(() => {
    let listener = () => render((x) => x + 1);
    window.addEventListener("language", listener);
    window.resumeSession = (v) => {
      if (v?.refresh)
        run(async () =>
          store((await api.post("/auth/refresh", { refresh: v.refresh })).data),
        );
    };
    bridge({ ready: true });
    return () => window.removeEventListener("language", listener);
  }, []);
  effect(() => {
    if (!data) return;
    let socket,
      timer,
      stop = false;
    function open() {
      if (stop || !tokens.access) return;
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws",
      );
      socket.onopen = () => socket.send(tokens.access);
      socket.onmessage = () => {
        connect(true);
        refresh().catch(() => connect(false));
      };
      socket.onclose = () => {
        connect(false);
        if (!stop)
          timer = setTimeout(async () => {
            try {
              await refresh();
              open();
            } catch (e) {
              if (e.response?.status === 401) {
                store({});
                set(null);
              } else open();
            }
          }, 2500);
      };
    }
    open();
    return () => {
      stop = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, [data?.me.id]);
  effect(() => {
    let h = setTimeout(() => say(""), 5000);
    return () => clearTimeout(h);
  }, [msg]);
  return (
    <>
      {msg && (
        <div role="status" className="toast" onClick={() => say("")}>
          {msg} ×
        </div>
      )}
      {data ? (
        <Dashboard data={data} act={act} live={live} />
      ) : demo ? (
        <DemoAccess run={run} busy={busy} />
      ) : (
        <Access run={run} busy={busy} />
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(
  <HashRouter>
    <NetworkStatus />
    <App />
  </HashRouter>,
);
