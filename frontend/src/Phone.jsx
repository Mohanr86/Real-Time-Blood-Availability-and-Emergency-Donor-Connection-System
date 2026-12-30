import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ChevronRight,
  Ellipsis,
  LogOut,
  Smartphone,
  X,
} from "lucide-react";
import art from "./art.svg";

let promptEvent;
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  promptEvent = event;
});
if (
  import.meta.env.PROD &&
  "serviceWorker" in navigator &&
  !window.ReactNativeWebView
) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

export function Install({ ta }) {
  const help = useRef(null);
  if (
    window.ReactNativeWebView ||
    navigator.standalone ||
    matchMedia("(display-mode: standalone)").matches
  )
    return null;
  return (
    <>
      <button
        className="installLink"
        type="button"
        onClick={async () => {
          if (!promptEvent) return help.current.showModal();
          const event = promptEvent;
          promptEvent = null;
          await event.prompt();
        }}
      >
        <Smartphone />
        {ta ? "முகப்புத் திரையில் சேர்" : "Add to home screen"}
      </button>
      <dialog ref={help} className="sheet" aria-label="Install LifeLink">
        <form method="dialog">
          <button aria-label="Close" className="light">
            <X />
          </button>
        </form>
        <h2>Install LifeLink</h2>
        <p>
          <b>iPhone</b> · In Safari, tap Share, then Add to Home Screen.
        </p>
        <p>
          <b>Android</b> · In Chrome, tap ⋮, then Install app or Add to Home
          screen.
        </p>
        <p>
          Use a secure HTTPS address. Live requests require internet access.
        </p>
      </dialog>
    </>
  );
}

const routes = {
  patient: ["Requests", "Blood search", "Settings"],
  donor: ["Alerts", "Blood search", "Settings"],
  hospital: ["Requests", "Blood search"],
  bank: ["Requests", "Inventory", "Appointments"],
  admin: ["Accounts", "Audit log"],
};
const words = {
  Overview: ["Home", "முகப்பு"],
  Requests: ["Requests", "கோரிக்கை"],
  "Blood search": ["Find blood", "தேடு"],
  Settings: ["Profile", "சுயவிவரம்"],
  Alerts: ["Alerts", "தகவல்"],
  Accounts: ["Accounts", "கணக்குகள்"],
  Inventory: ["Stock", "இருப்பு"],
  Appointments: ["Visits", "வருகை"],
  "Audit log": ["History", "பதிவு"],
};

export function PhoneNav({ role, nav, page, t, ta, logout, count }) {
  const modal = useRef(null);
  const direct = ["Overview", ...routes[role]];
  const other = Object.keys(nav).filter((name) => !direct.includes(name));
  useEffect(() => {
    modal.current?.close();
    window.scrollTo(0, 0);
  }, [page]);
  return (
    <div className="phoneOnly">
      <nav className="dock" aria-label="Main">
        {direct.map((name) => {
          const Icon = nav[name];
          return (
            <Link
              key={name}
              to={"/" + name}
              aria-current={page === name ? "page" : undefined}
            >
              <Icon />
              {words[name][Number(ta)]}
              {name === "Alerts" && count > 0 && <b>{count}</b>}
            </Link>
          );
        })}
        <button
          aria-haspopup="dialog"
          className={other.includes(page) ? "selected" : ""}
          onClick={() => modal.current.showModal()}
        >
          <Ellipsis />
          {ta ? "மேலும்" : "More"}
        </button>
      </nav>
      <dialog ref={modal} className="sheet" aria-label="More">
        <form method="dialog">
          <button aria-label="Close" className="light">
            <X />
          </button>
        </form>
        <h2>{ta ? "மேலும்" : "More"}</h2>
        {other.map((name) => {
          const Icon = nav[name];
          return (
            <Link
              key={name}
              to={"/" + name}
              onClick={() => modal.current.close()}
            >
              <Icon />
              {t(name)}
              <ChevronRight />
            </Link>
          );
        })}
        <Install ta={ta} />
        <button onClick={logout}>
          <LogOut />
          {t("Sign out")}
        </button>
      </dialog>
    </div>
  );
}

export function PhoneHome({ data, nav, ta, t }) {
  const { me, cases, alerts, accounts, stock } = data;
  const open = cases.filter(
    (c) =>
      !["Fulfilled", "Cancelled", "Rejected", "Expired"].includes(c.status),
  );
  const actions = {
    patient: [
      ["Requests", "Request blood", "இரத்தம் கோரவும்"],
      ["Blood search", "Find a blood bank", "இரத்த வங்கி தேடு"],
    ],
    donor: [
      ["Alerts", "Check invitations", "அழைப்புகள்"],
      ["Settings", "Update availability", "நிலையை மாற்று"],
    ],
    hospital: [
      ["Requests", "Review requests", "கோரிக்கைகள்"],
      ["Blood search", "Find blood", "இரத்தம் தேடு"],
    ],
    bank: [
      ["Requests", "Review requests", "கோரிக்கைகள்"],
      ["Inventory", "Manage stock", "இருப்பு"],
      ["Appointments", "Donation visits", "வருகைகள்"],
    ],
    admin: [
      ["Accounts", "Review accounts", "கணக்குகள்"],
      ["Audit log", "View activity", "செயல் பதிவு"],
    ],
  }[me.role];
  const summary = {
    donor: [
      alerts.filter((a) => a.status === "Invited").length,
      "New invitations",
      "புதிய அழைப்புகள்",
    ],
    admin: [
      accounts.filter((x) => !x.verified && x.active).length,
      "Pending reviews",
      "சரிபார்ப்புகள்",
    ],
    bank: [
      stock.filter((s) => s.bank === me.id).reduce((v, s) => v + s.quantity, 0),
      "Confirmed units",
      "உறுதியான அலகுகள்",
    ],
  }[me.role] || [open.length, "Active requests", "நடப்புக் கோரிக்கைகள்"];
  return (
    <div className="phoneOnly quick">
      <div className="summary">
        <div>
          <strong>{summary[0]}</strong>
          <p>{summary[ta ? 2 : 1]}</p>
        </div>
        <img alt="" src={art} />
      </div>
      {actions.map(([name, en, tm], i) => {
        const Icon = nav[name];
        return (
          <Link key={name} className={i === 0 ? "primary" : ""} to={"/" + name}>
            <Icon />
            {ta ? tm : en}
            <ArrowRight />
          </Link>
        );
      })}
      {me.role === "donor" && (
        <p>
          {me.group} ·{" "}
          {me.available ? "Available for invitations" : "Invitations paused"}
        </p>
      )}
      {open.length > 0 && (
        <>
          <h3>{t("Requests")}</h3>
          {open.map((c) => (
            <Link
              key={c.id}
              to={me.role === "admin" ? "/Accounts" : "/Requests"}
            >
              <span>
                {c.group} · {c.component} × {c.count}
                <small>
                  {c.status} · {c.received}/{c.count} received
                </small>
              </span>
              <ChevronRight />
            </Link>
          ))}
        </>
      )}
    </div>
  );
}

export function NetworkStatus() {
  const [online, set] = useState(navigator.onLine);
  useEffect(() => {
    const update = () => set(navigator.onLine);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  return (
    !online && (
      <div role="alert" className="offline">
        Offline · Information may be outdated. Contact your hospital directly.
      </div>
    )
  );
}
