import { nearby } from "./gps.mjs";
import inventory from "./inventory.json";
import samples from "./samples.json";
import React, { useEffect, useState } from "react";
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
const states = {
  UNKNOWN: "? Sin verificar",
  SOLO: "✓ 0 con un ocupante",
  TWO: "2+ Solo dos o más",
  CLOSED: "× Acceso cerrado",
  REVERSE: "↶ Sentido contrario",
};
const showcase = import.meta.env.MODE === "pages";
function App() {
  const [access, A] = useState("");
  const [route, R] = useState("A6-IN"),
    [data, D] = useState(null),
    [tick, T] = useState(0),
    [error, E] = useState(""),
    [gps, G] = useState(""),
    [demo, M] = useState("");
  const [, render] = useState(0);
  useEffect(() => {
    let alive = true;
    function clear() {
      D(null);
      alive = false;
      E("Consulta interrumpida. Actualiza en parado.");
    }
    const start = performance.now();
    if (showcase) {
      E(
        "Demostración sin conexión a la API. Explora las muestras al final de la página.",
      );
      return;
    }
    if (!navigator.onLine) clear();
    else
      fetch(
        "/api/vao-status?corridor=" +
          route +
          (access ? "&access=" + encodeURIComponent(access) : ""),
        {
          cache: "no-store",
          signal: AbortSignal.timeout(6000),
        },
      )
        .then(async (r) => {
          if (!r.ok) throw Error();
          const x = await r.json();
          if (alive && x.corridor === route) D({ ...x, start });
        })
        .catch(() => {
          if (alive) {
            D(null);
            E("Sin respuesta del servidor");
          }
        });
    const id = setInterval(() => render((x) => x + 1), 500);
    window.addEventListener("offline", clear);
    window.addEventListener("pagehide", clear);
    document.addEventListener("visibilitychange", clear);
    return () => {
      alive = false;
      clearInterval(id);
      window.removeEventListener("offline", clear);
      window.removeEventListener("pagehide", clear);
      document.removeEventListener("visibilitychange", clear);
    };
  }, [route, tick, access]);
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
    ev.complete &&
    !ev.error &&
    ev.panels.length &&
    ev.panels.every(
      (p) =>
        Date.now() - Date.parse(p.observed) < 60000 &&
        Date.now() >= Date.parse(p.observed),
    );
  // Sin inventario de accesos real, se bloquea cualquier estado operativo.
  const entries = inventory.filter((a) => a.route === route);
  const status =
    valid &&
    access === data.access &&
    inventory.some((a) => a.route === route && a.id === data.access)
      ? data.status
      : "UNKNOWN";
  const gpsRequest = React.useRef(0);
  function reset() {
    gpsRequest.current++;
    G("");
    D(null);
    E("");
    T((x) => x + 1);
  }
  return (
    <main className="max-w-xl mx-auto p-5 space-y-5">
      <header className="flex items-center gap-3">
        <img src="./icon.svg" width="48" alt="" />
        <h1 className="text-2xl font-bold">¿Paso VAO 0?</h1>
        <span className="ml-auto text-teal-200 text-sm">ES · Turismo</span>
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
      <section
        className="rounded-3xl bg-slate-800 border border-slate-600 p-6 space-y-3"
        aria-live="polite"
      >
        <p className="uppercase tracking-widest text-xs text-teal-200">
          Etiqueta 0 · 1 ocupante
        </p>
        <h2 className="font-bold text-3xl">{states[status]}</h2>
        {status === "UNKNOWN" && (
          <p>
            No entres solo basándote en esta consulta. Tampoco se confirma la
            apertura para 2+.
          </p>
        )}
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
          Edad de señal ·{" "}
          {age === null ? "Sin observación" : Math.floor(age) + " s"} · Caché 60
          s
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
        {data?.source} · {ev?.error || error}{" "}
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
          <select onChange={(e) => M(e.target.value)}>
            <option value="">Elegir muestra</option>
            {Object.keys(states).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        {demo && (
          <div
            className={
              "p-4 border-2 border-dashed " +
              ({ SOLO: "text-green-200", TWO: "text-amber-200" }[demo] ||
                "text-white")
            }
          >
            DEMO · VÍA FICTICIA · NO USAR PARA CIRCULAR
            <p>{states[samples[demo].status]}</p>
            <p>{samples[demo].reason}</p>
            {samples[demo].evidence.panels.map((p) => (
              <p key={p.id}>
                {p.id} · {p.text}
              </p>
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
