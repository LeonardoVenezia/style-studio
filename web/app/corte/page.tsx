"use client";

import { useState } from "react";
import {
  PRENDAS,
  TALLES,
  armarCorte,
  bajarPdf,
  type CorteRequest,
  type CorteResumen,
  type Familia,
} from "@/lib/corte";

const MEDIDAS: Record<Familia, [string, string][]> = {
  pollera: [["cintura", "Cintura"], ["cadera", "Cadera"]],
  pantalon: [["cintura", "Cintura"], ["cadera", "Cadera"]],
  remera: [["busto", "Busto"], ["hombro", "Hombro"]],
};

export default function Corte() {
  const [familia, setFamilia] = useState<Familia>("pollera");
  const [talle, setTalle] = useState("M");
  const [propias, setPropias] = useState(false);
  const [medidas, setMedidas] = useState<Record<string, string>>({});
  const [largo, setLargo] = useState("");
  const [res, setRes] = useState<CorteResumen | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const prenda = PRENDAS.find((p) => p.id === familia)!;

  function pedido(): CorteRequest {
    const m: Record<string, number> = {};
    if (propias)
      for (const [k, v] of Object.entries(medidas)) {
        const n = Number(v.replace(",", "."));
        if (v.trim() && Number.isFinite(n)) m[k] = n;
      }
    const l = Number(largo.replace(",", "."));
    return { familia, talle, medidas: m, ...(prenda.largo && largo.trim() && l > 0 ? { largo: l } : {}) };
  }

  async function run(job: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await job();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Algo salió mal");
    } finally {
      setBusy(false);
    }
  }

  const ver = () =>
    run(async () => {
      setRes(await armarCorte(pedido()));
    });
  const bajar = () => run(() => bajarPdf(pedido()));

  const campo = "w-full rounded-lg border border-sage/50 bg-white p-2";

  return (
    <main className="mx-auto grid max-w-5xl gap-6 p-4 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <section className="space-y-4">
        <h1 className="text-2xl font-semibold">Patrones de corte</h1>
        <p>Elegí la prenda y tu talle. Te armo el molde para imprimir en casa, a escala real.</p>

        <fieldset className="space-y-2">
          <legend className="font-medium">1. Prenda</legend>
          {PRENDAS.map((p) => (
            <label
              key={p.id}
              className={`flex cursor-pointer flex-col rounded-lg border p-3 ${
                familia === p.id ? "border-sage bg-sage/15" : "border-sage/40"
              }`}
            >
              <input
                type="radio"
                name="prenda"
                className="sr-only"
                checked={familia === p.id}
                onChange={() => {
                  setFamilia(p.id);
                  setMedidas({});
                  setLargo("");
                  setRes(null);
                  setError("");
                }}
              />
              <span className="font-medium">{p.nombre}</span>
              <span className="text-sm">{p.detalle}</span>
            </label>
          ))}
        </fieldset>

        <label className="block">
          <span className="font-medium">2. Talle</span>
          <select className={campo} value={talle} onChange={(e) => { setTalle(e.target.value); setRes(null); }}>
            {TALLES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>

        <div className="space-y-2">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={propias} onChange={(e) => { setPropias(e.target.checked); setRes(null); }} />
            Quiero usar mis medidas (en cm)
          </label>
          {propias && (
            <div className="grid grid-cols-2 gap-2">
              {MEDIDAS[familia].map(([k, n]) => (
                <label key={k}>
                  {n}
                  <input
                    inputMode="decimal"
                    className={campo}
                    placeholder="del talle"
                    value={medidas[k] ?? ""}
                    onChange={(e) => setMedidas({ ...medidas, [k]: e.target.value })}
                  />
                </label>
              ))}
            </div>
          )}
          {prenda.largo && (
            <label className="block">
              Largo de la prenda en cm (opcional)
              <input
                inputMode="decimal"
                className={campo}
                placeholder={familia === "pollera" ? "60" : "62"}
                value={largo}
                onChange={(e) => setLargo(e.target.value)}
              />
            </label>
          )}
        </div>

        <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={ver}>
          {busy ? "Trabajando…" : "Ver el molde"}
        </button>
        {error && <p role="alert" className="text-clay">{error}</p>}
      </section>

      <section className="space-y-3">
        {res ? (
          <>
            <div className="overflow-auto rounded-lg border border-sage/30 bg-white p-2 [&_svg]:h-auto [&_svg]:w-full" aria-label="Vista previa del molde" dangerouslySetInnerHTML={{ __html: res.svg }} />
            <p>
              Se imprime en <strong>{res.paginas_a4} hojas A4</strong>. Al imprimir, elegí tamaño real (100%, sin
              “ajustar a la página”) y chequeá que el cuadrado de control mida 5 × 5 cm.
            </p>
            {res.warnings.length > 0 && (
              <ul className="list-disc pl-5 text-sm">
                {res.warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            )}
            <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={bajar}>
              Descargar PDF
            </button>
          </>
        ) : (
          <p className="rounded-lg border border-dashed border-sage/50 p-6 text-center">
            Acá vas a ver el molde con los márgenes de costura.
          </p>
        )}
      </section>
    </main>
  );
}
