import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Droplet, Heart, Moon, Sun, UserRound,
  ChevronRight,
  Ellipsis,
  LogOut,
  Smartphone,
  X,
} from "lucide-react";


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

const rolesTitle = {donor:"Ready to help?", hospital:"Care starts here", bank:"Every unit matters", admin:"A trusted community"};
const actionHelp = {Requests:"Track requests and the next step", "Blood search":"Search by blood group and component", Alerts:"View donation invitations", Settings:"Manage your profile and preferences", Inventory:"Review available blood units", Appointments:"Coordinate donation visits", Accounts:"Manage community access", "Audit log":"Review the activity history"};
export function PhoneHeader() {
 const [dark,setDark]=useState(localStorage.getItem("lifelink-theme")==="dark");
 useEffect(()=>{document.documentElement.dataset.theme=dark?"dark":"light";localStorage.setItem("lifelink-theme",dark?"dark":"light");},[dark]);
 return <div className="phoneOnly brandBar"><Link to="/Overview"><span><Droplet fill="currentColor" /></span>LifeLink</Link><button className="light" aria-label={dark?"Use light theme":"Use dark theme"} onClick={()=>setDark(!dark)}>{dark?<Sun/>:<Moon/>}</button></div>;
}
export function PhoneProfile({me,nav,t}) {
 return <div className="phoneOnly profileIntro"><div className="profilePerson"><span><UserRound/></span><div><h2>{me.name}</h2><p>{me.role === "bank"?"Blood bank":me.role} account</p><small className="accountBadge">{me.role==="donor"?(me.available?"Available donor":"Invitations paused"):"Signed in"}</small></div></div><h3>My activity</h3><div className="profileLinks">{Object.entries(nav).filter(([n])=>!["Settings","Overview"].includes(n)).map(([n,I])=><Link key={n} to={"/"+n}><I/>{t(n)}<ChevronRight/></Link>)}</div><h3>Preferences</h3></div>;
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
      <div className="welcome"><small>{ta ? "LifeLink வரவேற்கிறது" : "Welcome to LifeLink"}</small><h2>{ta ? "ஒவ்வொரு துளியும் ஒரு உயிர்." : "A little help. A life changed."}</h2><p>{ta ? "இரத்தம் தேவைப்படுவோரை உதவ விரும்புவோருடன் இணைக்கிறோம்." : "Connect with your care team and make every donation count."}</p></div>
      <div className="summary"><Heart /><h2>{me.role === "patient" ? "Need blood?" : rolesTitle[me.role]}</h2><p>{summary[0]} {summary[ta ? 2 : 1].toLowerCase()}</p><Link className="primary" to={"/"+actions[0][0]}>{ta ? actions[0][2] : actions[0][1]}<ArrowRight /></Link></div>
      <h3>{ta ? "எப்படி உதவலாம்" : "How can we help?"}</h3>
      {actions.map(([name, en, tm], i) => {
        const Icon = nav[name];
        return (
          <Link key={name} className="actionTile" to={"/" + name}>
            <Icon />
            <span>{ta ? tm : en}<small>{actionHelp[name]}</small></span>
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
