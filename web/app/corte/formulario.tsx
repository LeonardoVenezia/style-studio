"use client";

import { useState } from "react";
import {
  ESCOTES,
  PRENDAS,
  TALLES,
  armarCorte,
  bajarPdf,
  type CorteRequest,
  type CorteResumen,
  type Escote,
  type Familia,
} from "@/lib/corte";

type Campo = [string, string];

const MEDIDAS: Record<Familia, Campo[]> = {
  pollera: [["cintura", "Cintura"], ["cadera", "Cadera"], ["cintura_a_cadera", "De cintura a cadera"]],
  pantalon: [
    ["cintura", "Cintura"],
    ["cadera", "Cadera"],
    ["cintura_a_cadera", "De cintura a cadera"],
    ["tiro", "Tiro (alto de entrepierna)"],
    ["cintura_al_suelo", "De cintura al piso"],
  ],
  remera: [["busto", "Busto"], ["hombro", "Largo de hombro"], ["cuello", "Contorno de cuello"], ["sisa", "Alto de sisa"]],
  vestido: [
    ["busto", "Busto"],
    ["cintura", "Cintura"],
    ["cadera", "Cadera"],
    ["alto", "Alto (estatura)"],
  ],
};

// Holgura = centímetros de aire que se suman a tu medida.
// Margenes de corte: son de la prenda, no del cuerpo. Vacio = el valor de la fuente
// (1,5 cm en costuras, 1 cm en curvas, 3 cm en dobladillos). El cuarto valor es la
// ayuda chica que va debajo del campo, no dentro de la etiqueta.
const MARGENES: [string, string, string, string][] = [
  ["margen_costura", "costuras", "1,5", ""],
  ["margen_curva", "curvas", "1", "sisa, escote"],
  ["margen_dobladillo", "dobladillo", "3", ""],
];

const HOLGURAS: Record<Familia, [string, string, string][]> = {
  pollera: [["holgura_cintura", "Holgura en cintura", "1"], ["holgura_cadera", "Holgura en cadera", "3"]],
  pantalon: [["holgura_cintura", "Holgura en cintura", "1"], ["holgura_cadera", "Holgura en cadera", "4"]],
  remera: [["holgura_busto", "Holgura en busto", "8"]],
  vestido: [["holgura_busto", "Holgura en busto", "8"], ["holgura_cadera", "Holgura en cadera", "3"]],
};

export default function Formulario() {
  const [familia, setFamilia] = useState<Familia>("pollera");
  const [talle, setTalle] = useState("M");
  const [propias, setPropias] = useState(false);
  const [medidas, setMedidas] = useState<Record<string, string>>({});
  const [largo, setLargo] = useState("");
  const [manga, setManga] = useState("");
  const [vuelo, setVuelo] = useState("");
  const [escote, setEscote] = useState<Escote>("redondo");
  const [escoteCm, setEscoteCm] = useState("");
  const [holg, setHolg] = useState<Record<string, string>>({});
  const [marg, setMarg] = useState<Record<string, string>>({});
  const [res, setRes] = useState<CorteResumen | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const prenda = PRENDAS.find((p) => p.id === familia)!;
  // La remera y el vestido llevan manga propia. En el vestido, de 40 cm para arriba el
  // motor la traza larga, con curva de codo y pinza de codo.
  const llevaManga = familia === "remera" || familia === "vestido";
  // El escote es de la remera y del vestido; la pollera y el pantalón no llevan.
  const llevaEscote = llevaManga;

  function pedido(): CorteRequest {
    const m: Record<string, number> = {};
    if (propias)
      for (const [k, v] of Object.entries(medidas)) {
        const n = Number(v.replace(",", "."));
        if (v.trim() && Number.isFinite(n)) m[k] = n;
      }
    const num = (v: string) => Number(v.replace(",", "."));
    const extra: Record<string, number> = {};
    if (prenda.largo && largo.trim() && num(largo) > 0) extra.largo = num(largo);
    if (llevaManga && manga.trim() && num(manga) > 0) extra.largo_manga = num(manga);
    if (familia === "vestido" && vuelo.trim() && num(vuelo) >= 0) extra.vuelo = num(vuelo);
    const escotePedido: { escote?: Escote; escote_cm?: number } = {};
    if (llevaEscote) {
      if (escote !== "redondo") escotePedido.escote = escote;
      if (escoteCm.trim() && num(escoteCm) > 0) escotePedido.escote_cm = num(escoteCm);
    }
    for (const [k] of HOLGURAS[familia]) {
      const v = holg[k];
      if (v && v.trim() && Number.isFinite(num(v))) extra[k] = num(v);
    }
    for (const [k] of MARGENES) {
      const v = marg[k];
      if (v && v.trim() && Number.isFinite(num(v))) extra[k] = num(v);
    }
    return { familia, talle, medidas: m, ...extra, ...escotePedido };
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
    <div className="grid gap-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <section className="space-y-4">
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
                  setManga("");
                  setVuelo("");
                  setEscote("redondo");
                  setEscoteCm("");
                  setHolg({});
                  setMarg({});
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
          <div className="grid grid-cols-2 gap-2">
            {HOLGURAS[familia].map(([k, n, d]) => (
              <label key={k}>
                {n} (cm)
                <input
                  inputMode="decimal"
                  className={campo}
                  placeholder={d}
                  value={holg[k] ?? ""}
                  onChange={(e) => setHolg({ ...holg, [k]: e.target.value })}
                />
              </label>
            ))}
          </div>
          <div className="grid grid-cols-3 items-start gap-2">
            {MARGENES.map(([k, n, d, ayuda]) => (
              <div key={k} className="flex flex-col">
                {/* Etiqueta de dos lineas como maximo y alto fijo de tres: los tres
                    campos de la fila arrancan a la misma altura. */}
                <span className="mb-1 flex h-10 items-end text-xs leading-tight">
                  Margen en {n} (cm)
                </span>
                <input
                  inputMode="decimal"
                  className={campo}
                  placeholder={d}
                  aria-label={`Margen en ${n} (cm)`}
                  value={marg[k] ?? ""}
                  onChange={(e) => setMarg({ ...marg, [k]: e.target.value })}
                />
                <span className="mt-1 h-4 text-[11px] leading-tight opacity-70">{ayuda}</span>
              </div>
            ))}
          </div>
          {llevaManga && (
            <label className="block">
              {familia === "vestido" ? "Largo de la manga en cm (opcional, 58 = manga larga)" : "Largo de la manga en cm (opcional)"}
              <input inputMode="decimal" className={campo} placeholder={familia === "vestido" ? "58" : "20"} value={manga} onChange={(e) => setManga(e.target.value)} />
            </label>
          )}
          {llevaEscote && (
            <div className="grid grid-cols-2 gap-2">
              <label>
                Escote
                <select
                  className={campo}
                  value={escote}
                  onChange={(e) => { setEscote(e.target.value as Escote); setRes(null); }}
                >
                  {ESCOTES.map((o) => (
                    <option key={o.id} value={o.id}>{o.nombre}</option>
                  ))}
                </select>
              </label>
              <label>
                Profundidad del escote (cm, opcional)
                <input
                  inputMode="decimal"
                  className={campo}
                  placeholder="de la fuente"
                  value={escoteCm}
                  onChange={(e) => { setEscoteCm(e.target.value); setRes(null); }}
                />
              </label>
            </div>
          )}
          {familia === "vestido" && (
            <label className="block">
              Vuelo de la falda en cm por costado (opcional, 0 = recta)
              <input inputMode="decimal" className={campo} placeholder="14" value={vuelo} onChange={(e) => setVuelo(e.target.value)} />
            </label>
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
    </div>
  );
}
