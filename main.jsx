import { nearby } from "./gps.mjs";
import inventory from "./inventory.json";
import rawSamples from "./examples.json";
const samples = rawSamples;
import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
const routes = {
  "A6-IN": "A-6 · Madrid",
  "A6-OUT": "A-6 · A Coruña",
  "GR-UP": "GR-3211 · PK creciente",
  "GR-DOWN": "GR-3211 · PK decreciente",
  "C58-IN": "C-58 · Barcelona",
  "C58-OUT": "C-58 · Ripollet",
};
import { useStatus } from "./useStatus.js";
const states = {
  UNKNOWN: [
    "?",
    "Sin verificar",
    "No entres solo sin confirmación en los paneles.",
    "bg-slate-800 text-white border-slate-500",
  ],
  SOLO: [
    "✓",
    "Abierto para 0",
    "Puedes entrar solo con etiqueta 0 si las señales lo confirman.",
    "bg-emerald-200 text-emerald-950 border-emerald-400",
  ],
  TWO: [
    "2+",
    "Solo 2 o más",
    "No entres con un solo ocupante.",
    "bg-amber-200 text-amber-950 border-amber-400",
  ],
  CLOSED: [
    "×",
    "Cerrado",
    "No entres al carril.",
    "bg-red-800 text-white border-red-400",
  ],
  REVERSE: [
    "↶",
    "Sentido contrario",
    "No entres en esta dirección.",
    "bg-red-800 text-white border-red-400",
  ],
};
function Signal({ status }) {
  const [icon, title, detail, color] = states[status] ?? states.UNKNOWN;
  return (
    <div className={"rounded-3xl p-5 sm:p-7 border-2 " + color}>
      <div className="flex items-center gap-3">
        <span
          aria-hidden="true"
          className="rounded-full border-2 border-current w-14 h-14 grid place-items-center text-3xl font-bold shrink-0"
        >
          {icon}
        </span>
        <h2 className="font-bold min-w-0 break-words text-2xl sm:text-4xl tracking-tight">
          {title}
        </h2>
      </div>
      <p className="mt-4 text-lg font-medium">{detail}</p>
    </div>
  );
}
const showcase = import.meta.env.MODE === "pages";
function App() {
  const [access, A] = useState("");
  const [route, R] = useState("A6-IN"),
    [tick, T] = useState(0),
    [gps, G] = useState(""),
    [demo, M] = useState("");
  const { data, error } = useStatus(route, access, tick, showcase);
  const ev = data?.evidence;
  const age =
    data?.ageSeconds == null
      ? null
      : data.ageSeconds + (performance.now() - data.start) / 1000;
  const valid =
    navigator.onLine &&
    data?.fresh &&
    age >= 0 &&
    age !== null &&
    age < 60 &&
    (ev.complete || ["CLOSED", "REVERSE"].includes(data.status)) &&
    !ev.error &&
    ev.panels.length &&
    ev.panels.every(
      (p) =>
        p.corridor === route &&
        p.access === access &&
        Date.now() - Date.parse(p.observed) < 60000 &&
        Date.now() >= Date.parse(p.observed),
    );
  // Sin inventario de accesos real, se bloquea cualquier estado operativo.
  const entries = inventory.filter((a) => a.route === route);
  const status =
    valid &&
    Object.hasOwn(states, data.status) &&
    access === data.access &&
    inventory.some(
      (a) => a.route === route && a.validated === true && a.id === data.access,
    )
      ? data.status
      : "UNKNOWN";
  const gpsRequest = React.useRef(0);
  function reset() {
    gpsRequest.current++;
    G("");

    T((x) => x + 1);
  }
  return (
    <main className="max-w-2xl mx-auto p-4 sm:p-7 space-y-4">
      <header className="flex items-center gap-3">
        <img src="./icon.svg" width="48" alt="" />
        <h1 className="text-2xl font-bold">¿Paso VAO 0?</h1>
        <span className="ml-auto text-teal-200 text-sm">BUS-VAO</span>
      </header>
      {showcase && (
        <p className="p-3 bg-amber-200 text-slate-950 font-bold rounded-xl">
          DEMO · Sin datos en directo. No usar para circular.
        </p>
      )}
      <p className="text-slate-200">
        Consulta en parado. Prevalecen las señales físicas. No manipules el
        teléfono al conducir.
      </p>
      <section className="grid sm:grid-cols-2 gap-2">
        <label>
          Corredor y sentido
          <select
            value={route}
            onChange={(e) => {
              A("");
              R(e.target.value);
              reset();
              M("");
            }}
          >
            {Object.entries(routes).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Acceso
          <select
            disabled={!entries.length}
            value={access}
            onChange={(e) => {
              A(e.target.value);
              reset();
              M("");
            }}
          >
            <option value="">
              {entries.length ? "Elige acceso" : "Sin cartografiar"}
            </option>
            {entries.map((a) => (
              <option key={a.id} value={a.id}>
                {a.label}
              </option>
            ))}
          </select>
        </label>
      </section>
      <section className="space-y-3" aria-live="polite" aria-atomic="true">
        <p className="uppercase tracking-widest text-xs text-teal-200">
          Etiqueta 0 · 1 ocupante
        </p>
        <Signal status={status} />
        <p className="text-slate-300 text-sm">
          {error || data?.reason || "Consultando…"}
        </p>
        <button
          hidden={showcase}
          className="bg-teal-200 text-slate-950"
          onClick={reset}
        >
          ↻ Actualizar consulta
        </button>
        <p className="text-sm">
          {!showcase && "Automático cada minuto · "}
          {age === null
            ? "Sin observación"
            : "Edad al recibir · " + Math.floor(data.ageSeconds) + " s"}
        </p>
      </section>
      <details open>
        <summary>Paneles e incidencias</summary>
        {ev?.panels.length
          ? ev.panels.map((p) => (
              <article key={p.id}>
                {p.access} · PK {p.pk ?? "—"} · {p.observed}
                <pre className="whitespace-pre-wrap">{p.text}</pre>
              </article>
            ))
          : "Sin texto de panel verificado."}
        <p>{ev?.incidents.join(" · ") || "Sin información de incidencias."}</p>
      </details>
      <details>
        <summary>Fuente y cobertura</summary>
        <p>
          {[
            data?.source || (route.startsWith("C58") ? "SCT" : "DGT"),
            ev?.error || error,
          ]
            .filter(Boolean)
            .join(" · ")}
        </p>
        <p>Consulta del servidor · {ev?.updated || "—"}</p>Sin accesos
        verificados.{" "}
        <a
          className="underline"
          href={
            route.startsWith("C58")
              ? "https://transit.gencat.cat/es/informacio-viaria/gestio-del-transit-i-mesures/carril-bus-vao/"
              : "https://nap.dgt.es/es/dataset?tags=pmv"
          }
        >
          Fuente oficial
        </a>
      </details>
      <details>
        <summary>Ubicación opcional</summary>No se guarda ni envía tu posición.
        Elige antes el sentido. El GPS solo propone una entrada.
        <button
          onClick={() => {
            const seq = ++gpsRequest.current;
            const manual = () => {
              if (seq === gpsRequest.current)
                G("Selecciona el acceso manualmente.");
            };
            if (!navigator.geolocation || !inventory.length) return manual();
            navigator.geolocation.getCurrentPosition(
              ({ coords }) => {
                if (seq !== gpsRequest.current) return;
                const candidate = nearby(coords, inventory, route);
                if (!candidate) return manual();
                G(candidate);
              },
              manual,
              { maximumAge: 0, timeout: 5000, enableHighAccuracy: true },
            );
          }}
        >
          Buscar acceso cercano
        </button>
        {gps && typeof gps === "object" ? (
          <button
            onClick={() => {
              A(gps.id);
              reset();
              M("");
            }}
          >
            Confirmar acceso aproximado · {gps.label}
          </button>
        ) : (
          gps
        )}
      </details>
      <details>
        <summary>Laboratorio · datos ficticios</summary>
        <label>
          Ejemplo sintético sin validez vial
          <select value={demo} onChange={(e) => M(e.target.value)}>
            <option value="">Elegir muestra</option>
            {Object.keys(states).map((k) => (
              <option key={k} value={k}>
                {states[k][1]}
              </option>
            ))}
          </select>
        </label>
        {demo && (
          <div
            className={
              "p-2 border-2 border-dashed " +
              ({ SOLO: "text-green-200", TWO: "text-amber-200" }[demo] ||
                "text-white")
            }
          >
            DEMO · VÍA FICTICIA · NO USAR PARA CIRCULAR
            <Signal status={demo} />
            <p>{samples[demo].reason}</p>
            {samples[demo].lines.map((line) => (
              <p key={line}>{line}</p>
            ))}
          </div>
        )}
      </details>
    </main>
  );
}
createRoot(document.getElementById("root")).render(<App />);
if (!showcase && import.meta.env.PROD && "serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js");
