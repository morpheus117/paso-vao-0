import { useEffect, useState } from "react";
export function useStatus(route, access, revision, showcase) {
  const [result, set] = useState({});
  const key = JSON.stringify([route, access, revision]);
  useEffect(() => {
    if (showcase) return;
    let pending, interval, expiry;
    function stop() {
      clearInterval(interval);
      clearTimeout(expiry);
      pending?.abort();
      pending = null;
      set({ key, error: "Consulta interrumpida. Sin verificación." });
    }
    async function refresh() {
      if (document.hidden || !navigator.onLine) {
        stop();
        return;
      }
      pending?.abort();
      const controller = (pending = new AbortController());
      const start = performance.now();
      const timeout = setTimeout(() => controller.abort(), 6000);
      const params = new URLSearchParams({ corridor: route });
      if (access) params.set("access", access);
      try {
        const r = await fetch("/api/vao-status?" + params, {
          cache: "no-store",
          signal: controller.signal,
        });
        if (!r.ok) throw Error();
        const x = await r.json();
        if (controller !== pending) return;
        if (
          x.corridor !== route ||
          x.access !== (access || null) ||
          !Array.isArray(x.evidence?.panels) ||
          !Array.isArray(x.evidence?.incidents)
        )
          throw Error();
        clearTimeout(expiry);
        const remaining =
          60000 - (performance.now() - start) - x.ageSeconds * 1000;
        if (x.fresh) {
          if (
            !Number.isFinite(x.ageSeconds) ||
            x.ageSeconds < 0 ||
            !(remaining > 0)
          )
            throw Error();
          expiry = setTimeout(
            () =>
              set({ key, error: "Señal caducada. Esperando nueva lectura." }),
            remaining,
          );
        }
        set({ key, data: { ...x, start } });
      } catch {
        if (controller === pending)
          set({ key, error: "Sin respuesta válida del servidor." });
      } finally {
        clearTimeout(timeout);
      }
    }
    function resume() {
      stop();
      if (!document.hidden && navigator.onLine) {
        refresh();
        interval = setInterval(refresh, 60000);
      }
    }
    resume();
    window.addEventListener("offline", stop);
    window.addEventListener("online", resume);
    window.addEventListener("pagehide", stop);
    window.addEventListener("pageshow", restore);
    function restore(e) {
      if (e.persisted) resume();
    }
    document.addEventListener("visibilitychange", resume);
    return () => {
      stop();
      window.removeEventListener("offline", stop);
      window.removeEventListener("online", resume);
      window.removeEventListener("pagehide", stop);
      window.removeEventListener("pageshow", restore);
      document.removeEventListener("visibilitychange", resume);
    };
  }, [key, showcase]);
  if (showcase) return { error: "Vista de ejemplo sin conexión a la API." };
  return result.key === key ? result : {};
}
