"use client";

import { useState, type ReactNode } from "react";
import {
  ESCOTES,
  PRENDAS,
  TALLES,
  armarCorte,
  bajarFicha,
  bajarPdf,
  type CorteRequest,
  type CorteResumen,
  type Escote,
  type Familia,
} from "@/lib/corte";
import ComoImprimir from "./impresion";

type Par = [string, string];

/** Centimetros con coma decimal, como el resto de las medidas de la pantalla. */
const cm = (v: number) => String(v).replace(".", ",");

const MEDIDAS: Record<Familia, Par[]> = {
  pollera: [["cintura", "Cintura"], ["cadera", "Cadera"], ["cintura_a_cadera", "De cintura a cadera"]],
  pantalon: [
    ["cintura", "Cintura"],
    ["cadera", "Cadera"],
    ["cintura_a_cadera", "De cintura a cadera"],
    ["tiro", "Tiro (alto de entrepierna)"],
    ["cintura_al_suelo", "De cintura al piso"],
  ],
  short: [
    ["cintura", "Cintura"],
    ["cadera", "Cadera"],
    ["cintura_a_cadera", "De cintura a cadera"],
    ["tiro", "Tiro (alto de entrepierna)"],
  ],
  remera: [["busto", "Busto"], ["hombro", "Largo de hombro"], ["cuello", "Contorno de cuello"], ["sisa", "Alto de sisa"]],
  buzo: [
    ["busto", "Busto"],
    ["hombro", "Largo de hombro"],
    ["cuello", "Contorno de cuello"],
    ["sisa", "Alto de sisa"],
    ["muneca", "Contorno de muñeca"],
  ],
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
  short: [["holgura_cintura", "Holgura en cintura", "1"], ["holgura_cadera", "Holgura en cadera", "4"]],
  remera: [["holgura_busto", "Holgura en busto", "8"]],
  buzo: [["holgura_busto", "Holgura en busto", "14"]],
  vestido: [["holgura_busto", "Holgura en busto", "8"], ["holgura_cadera", "Holgura en cadera", "3"]],
};

// Fila de campo: la etiqueta ocupa siempre el alto de dos lineas y la ayuda va
// debajo, en un renglon reservado. Asi dos campos de la misma fila arrancan a
// la misma altura aunque una etiqueta entre en una linea y la otra necesite dos.
// Todo campo del formulario pasa por aca: el que agregue uno nuevo no puede
// desalinear la fila.
function Campo({
  label,
  ayuda,
  children,
}: {
  label: string;
  ayuda?: string;
  children: ReactNode;
}) {
  return (
    <label className="flex flex-col">
      <span className="mb-1 flex h-10 items-end text-sm font-medium leading-tight">{label}</span>
      {children}
      <span className="mt-1 h-4 text-[11px] leading-tight opacity-70">{ayuda ?? ""}</span>
    </label>
  );
}

export default function Formulario() {
  const [familia, setFamilia] = useState<Familia>("pollera");
  const [talle, setTalle] = useState("M");
  const [propias, setPropias] = useState(false);
  const [medidas, setMedidas] = useState<Record<string, string>>({});
  const [largo, setLargo] = useState("");
  const [manga, setManga] = useState("");
  const [vuelo, setVuelo] = useState("");
  const [escote, setEscote] = useState<Escote>("redondo");
  const [cintura, setCintura] = useState<"rigida" | "elastica">("rigida");
  const [pinzas, setPinzas] = useState<"cintura" | "ninguna">("cintura");
  const [pinzasUbic, setPinzasUbic] = useState<"repartidas" | "al_centro" | "al_costado">("repartidas");
  const [bolsillos, setBolsillos] = useState<"ninguno" | "delantero" | "trasero" | "ambos">("ninguno");
  const [bolsilloAncho, setBolsilloAncho] = useState("");
  const [bolsilloAlto, setBolsilloAlto] = useState("");
  const [bolsilloAltura, setBolsilloAltura] = useState("");
  const [bolsilloTipo, setBolsilloTipo] = useState<"parche" | "vivo">("parche");
  const [bolsilloBoca, setBolsilloBoca] = useState("");
  const [bocaPierna, setBocaPierna] = useState("");
  const [cinturilla, setCinturilla] = useState("");
  const [escoteCm, setEscoteCm] = useState("");
  const [holg, setHolg] = useState<Record<string, string>>({});
  const [marg, setMarg] = useState<Record<string, string>>({});
  const [res, setRes] = useState<CorteResumen | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const prenda = PRENDAS.find((p) => p.id === familia)!;
  // La remera y el vestido llevan manga propia. En el vestido, de 40 cm para arriba el
  // motor la traza larga, con curva de codo y pinza de codo.
  const llevaManga = familia === "remera" || familia === "vestido" || familia === "buzo";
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
    const escotePedido: {
      escote?: Escote;
      escote_cm?: number;
      cintura?: "rigida" | "elastica";
      pinzas?: "cintura" | "ninguna";
      pinzas_ubicacion?: "repartidas" | "al_centro" | "al_costado";
      bolsillos?: "delantero" | "trasero" | "ambos";
      bolsillo_ancho?: number;
      bolsillo_alto?: number;
      bolsillo_bajo_cintura?: number;
      bolsillo_tipo?: "parche" | "vivo";
      bolsillo_boca?: number;
      boca_cm?: number;
      cinturilla_cm?: number;
    } = {};
    if ((familia === "pollera" || familia === "pantalon") && cinturilla.trim() && Number.isFinite(num(cinturilla)))
      escotePedido.cinturilla_cm = num(cinturilla);
    if (familia === "short") escotePedido.cintura = "elastica";
    if ((familia === "pantalon" || familia === "short") && bocaPierna.trim() && Number.isFinite(num(bocaPierna)))
      escotePedido.boca_cm = num(bocaPierna);
    else if ((familia === "pollera" || familia === "pantalon") && cintura === "elastica")
      escotePedido.cintura = "elastica";

    if (familia === "pollera" && cintura !== "elastica") {
      escotePedido.pinzas = pinzas;
      if (pinzas === "cintura" && pinzasUbic !== "repartidas") escotePedido.pinzas_ubicacion = pinzasUbic;
    }
    if ((familia === "pollera" || familia === "pantalon" || familia === "short") && bolsillos !== "ninguno") {
      escotePedido.bolsillos = bolsillos;
      if (bolsilloAncho.trim() && Number.isFinite(num(bolsilloAncho))) escotePedido.bolsillo_ancho = num(bolsilloAncho);
      if (bolsilloAlto.trim() && Number.isFinite(num(bolsilloAlto))) escotePedido.bolsillo_alto = num(bolsilloAlto);
      if (bolsilloAltura.trim() && Number.isFinite(num(bolsilloAltura))) escotePedido.bolsillo_bajo_cintura = num(bolsilloAltura);
      escotePedido.bolsillo_tipo = bolsilloTipo;
      if (bolsilloTipo === "vivo" && bolsilloBoca.trim() && Number.isFinite(num(bolsilloBoca))) escotePedido.bolsillo_boca = num(bolsilloBoca);
    }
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
  const bajarPlotter = () => run(() => bajarPdf(pedido(), "plotter"));
  const bajarFichaTec = () => run(() => bajarFicha(pedido()));

  const campo = "w-full rounded-lg border border-sage/50 bg-white p-2";
  const llevaBolsillos = familia === "pollera" || familia === "pantalon" || familia === "short";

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
                  setCintura("rigida");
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

        <Campo label="2. Talle">
          <select className={campo} value={talle} onChange={(e) => { setTalle(e.target.value); setRes(null); }}>
            {TALLES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </Campo>

        <div className="space-y-2">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={propias} onChange={(e) => { setPropias(e.target.checked); setRes(null); }} />
            Quiero usar mis medidas (en cm)
          </label>
          {propias && (
            <div className="grid grid-cols-2 gap-2">
              {MEDIDAS[familia].map(([k, n]) => (
                <Campo key={k} label={n} ayuda="vacío = del talle">
                  <input
                    inputMode="decimal"
                    className={campo}
                    value={medidas[k] ?? ""}
                    onChange={(e) => setMedidas({ ...medidas, [k]: e.target.value })}
                  />
                </Campo>
              ))}
            </div>
          )}
        </div>

        <fieldset className="space-y-2">
          <legend className="font-medium">3. Cómo la querés</legend>
          <p className="text-sm">Todo opcional: lo que dejes vacío sale como la prenda base.</p>
          <div className="grid grid-cols-1 items-start gap-2 sm:grid-cols-2">
            {prenda.largo && (
              <Campo label="Largo de la prenda (cm)" ayuda={`de ${prenda.largo[0]} a ${prenda.largo[1]}`}>
                <input
                  inputMode="decimal"
                  className={campo}
                  value={largo}
                  onChange={(e) => setLargo(e.target.value)}
                />
              </Campo>
            )}
            {llevaManga && (
              <Campo
                label="Largo de la manga (cm)"
                ayuda={familia === "vestido" ? "vacío = corta; 58 = larga" : "vacío = corta"}
              >
                <input inputMode="decimal" className={campo} value={manga} onChange={(e) => setManga(e.target.value)} />
              </Campo>
            )}
            {(familia === "pollera" || familia === "pantalon" || familia === "short") && (
              <Campo label="Cintura" ayuda="con cierre = cinturilla y cierre">
                <select
                  className={campo}
                  value={cintura}
                  onChange={(e) => { setCintura(e.target.value as "rigida" | "elastica"); setRes(null); }}
                >
                  <option value="rigida">Con cierre</option>
                  <option value="elastica">Elástica</option>
                </select>
              </Campo>
            )}
            {llevaEscote && (
              <Campo label="Escote">
                <select
                  className={campo}
                  value={escote}
                  onChange={(e) => { setEscote(e.target.value as Escote); setRes(null); }}
                >
                  {ESCOTES.map((o) => (
                    <option key={o.id} value={o.id}>{o.nombre}</option>
                  ))}
                </select>
              </Campo>
            )}
            {familia === "vestido" && (
              <Campo label="Vuelo de la falda por costado (cm)" ayuda="vacío = recta">
                <input inputMode="decimal" className={campo} value={vuelo} onChange={(e) => setVuelo(e.target.value)} />
              </Campo>
            )}
            {llevaBolsillos && (
              <Campo label="Bolsillos" ayuda={bolsilloTipo === "vivo" ? "de vivo, con ribete" : "parche, se pespuntea"}>
                <select
                  className={campo}
                  value={bolsillos}
                  onChange={(e) => { setBolsillos(e.target.value as "ninguno" | "delantero" | "trasero" | "ambos"); setRes(null); }}
                >
                  <option value="ninguno">Sin bolsillos</option>
                  <option value="delantero">Adelante</option>
                  <option value="trasero">Atrás</option>
                  {bolsilloTipo === "parche" && <option value="ambos">Los dos</option>}
                </select>
              </Campo>
            )}
            {llevaBolsillos && bolsillos !== "ninguno" && (
              <Campo label="Tipo de bolsillo">
                <select
                  className={campo}
                  value={bolsilloTipo}
                  onChange={(e) => {
                    const t = e.target.value as "parche" | "vivo";
                    setBolsilloTipo(t);
                    // el vivo va de a uno: si estaba en "Los dos", queda el delantero
                    if (t === "vivo" && bolsillos === "ambos") setBolsillos("delantero");
                    setRes(null);
                  }}
                >
                  <option value="parche">De parche</option>
                  <option value="vivo">De vivo</option>
                </select>
              </Campo>
            )}
          </div>
        </fieldset>

        <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={ver}>
          {busy ? "Trabajando…" : "Ver el molde"}
        </button>
        {error && <p role="alert" className="text-clay">{error}</p>}

        <details className="rounded-lg border border-sage/40 bg-white p-3">
          <summary className="cursor-pointer font-medium">Ajustes finos (opcional)</summary>
          <p className="mt-2 text-sm">
            Holgura es el aire entre el cuerpo y la prenda: más centímetros, más suelta. Los márgenes ya están
            incluidos en el molde. Si no sabés qué poner, dejalo vacío.
          </p>
          <div className="mt-3 space-y-2">
            <div className="grid grid-cols-2 gap-2">
              {HOLGURAS[familia].map(([k, n, d]) => (
                <Campo key={k} label={`${n} (cm)`} ayuda={`vacío = ${d}`}>
                  <input
                    inputMode="decimal"
                    className={campo}
                    value={holg[k] ?? ""}
                    onChange={(e) => setHolg({ ...holg, [k]: e.target.value })}
                  />
                </Campo>
              ))}
            </div>
            <div className="grid grid-cols-3 items-start gap-2">
              {MARGENES.map(([k, n, d, ayuda]) => (
                <Campo key={k} label={`Margen en ${n} (cm)`} ayuda={ayuda ? `${ayuda} · vacío = ${d}` : `vacío = ${d}`}>
                  <input
                    inputMode="decimal"
                    className={campo}
                    value={marg[k] ?? ""}
                    onChange={(e) => setMarg({ ...marg, [k]: e.target.value })}
                  />
                </Campo>
              ))}
            </div>
            {(familia === "pollera" || familia === "pantalon") && (
              <Campo label="Ancho de cinturilla (cm)" ayuda="vacío = 4; va de 2 a 8">
                <input inputMode="decimal" className={campo} value={cinturilla} onChange={(e) => { setCinturilla(e.target.value); setRes(null); }} />
              </Campo>
            )}
            {familia === "pollera" && cintura !== "elastica" && (
              <div className="grid grid-cols-2 items-start gap-2">
                <Campo label="Pinzas" ayuda="vacío = las de la fuente">
                  <select
                    className={campo}
                    value={pinzas}
                    onChange={(e) => { setPinzas(e.target.value as "cintura" | "ninguna"); setRes(null); }}
                  >
                    <option value="cintura">De cintura</option>
                    <option value="ninguna">Sin pinzas</option>
                  </select>
                </Campo>
                {pinzas === "cintura" && (
                  <Campo label="Ubicación de las pinzas" ayuda="vacío = repartidas">
                    <select
                      className={campo}
                      value={pinzasUbic}
                      onChange={(e) => { setPinzasUbic(e.target.value as "repartidas" | "al_centro" | "al_costado"); setRes(null); }}
                    >
                      <option value="repartidas">Repartidas</option>
                      <option value="al_centro">Al centro</option>
                      <option value="al_costado">Al costado</option>
                    </select>
                  </Campo>
                )}
              </div>
            )}
            {(familia === "pantalon" || familia === "short") && (
              <div className="grid grid-cols-2 items-start gap-2">
                <Campo label="Boca de la pierna (cm)" ayuda="vacío = la de la fórmula; si el molde no llega, se ajusta al máximo y te avisa">
                  <input inputMode="decimal" className={campo} value={bocaPierna} onChange={(e) => { setBocaPierna(e.target.value); setRes(null); }} />
                </Campo>
              </div>
            )}
            {llevaEscote && (
              <div className="grid grid-cols-2 items-start gap-2">
                <Campo label="Profundidad del escote (cm)" ayuda="vacío = según la prenda">
                  <input
                    inputMode="decimal"
                    className={campo}
                    value={escoteCm}
                    onChange={(e) => { setEscoteCm(e.target.value); setRes(null); }}
                  />
                </Campo>
              </div>
            )}
            {llevaBolsillos && bolsillos !== "ninguno" && (
              <div className="grid grid-cols-2 items-start gap-2">
                <Campo label="Altura bajo la cintura (cm)" ayuda="vacío = la de la fuente">
                  <input inputMode="decimal" className={campo} value={bolsilloAltura} onChange={(e) => { setBolsilloAltura(e.target.value); setRes(null); }} />
                </Campo>
                {bolsilloTipo === "vivo" ? (
                  <Campo label="Boca del bolsillo (cm)" ayuda="vacío = 13">
                    <input inputMode="decimal" className={campo} value={bolsilloBoca} onChange={(e) => { setBolsilloBoca(e.target.value); setRes(null); }} />
                  </Campo>
                ) : (
                  <Campo label="Ancho del bolsillo (cm)" ayuda="vacío = 14">
                    <input inputMode="decimal" className={campo} value={bolsilloAncho} onChange={(e) => { setBolsilloAncho(e.target.value); setRes(null); }} />
                  </Campo>
                )}
              </div>
            )}
            {llevaBolsillos && bolsillos !== "ninguno" && bolsilloTipo === "parche" && (
              <div className="grid grid-cols-2 items-start gap-2">
                <Campo label="Alto del bolsillo (cm)" ayuda="vacío = 16">
                  <input inputMode="decimal" className={campo} value={bolsilloAlto} onChange={(e) => { setBolsilloAlto(e.target.value); setRes(null); }} />
                </Campo>
              </div>
            )}
          </div>
        </details>
      </section>

      <section className="space-y-3">
        {res ? (
          <>
            <div className="overflow-auto rounded-lg border border-sage/30 bg-white p-2 [&_svg]:h-auto [&_svg]:w-full" aria-label="Vista previa del molde" dangerouslySetInnerHTML={{ __html: res.svg }} />
            {res.warnings.length > 0 && (
              <ul className="list-disc pl-5 text-sm">
                {res.warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            )}
            <div className="space-y-3">
              <div>
                <button className="w-full rounded-lg border border-sage px-4 py-3 font-medium text-sage disabled:opacity-40" disabled={busy} onClick={bajarFichaTec}>
                  Ficha técnica (para el taller)
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  Medidas por talle, plan de corte, materiales, costuras con código y control por paso.
                </p>
              </div>
              <div>
                <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={bajar}>
                  PDF A4
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  Para imprimir en casa y pegar las hojas: trae el molde y la hoja de armado.
                </p>
                <p className="mt-1 text-sm">
                  El PDF es lo que se guarda y lo que se lleva a la mesa de corte. La pantalla no guarda nada: si
                  cerrás, se pierde.
                </p>
                <p className="mt-2">
                  Se imprime en <strong>{res.paginas_a4} hojas A4</strong>.
                </p>
                <div className="mt-2">
                  <ComoImprimir formato="a4" />
                </div>
              </div>
              <div>
                <button
                  className="w-full rounded-lg border border-sage px-4 py-3 font-medium text-sage disabled:opacity-40"
                  disabled={busy || !res.plotter?.entra}
                  onClick={bajarPlotter}
                >
                  Plotter
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  {res.plotter?.entra
                    ? `Una sola hoja de ${cm(res.plotter.ancho_cm)} x ${cm(res.plotter.alto_cm)} cm, para el taller.`
                    : `No entra en un rollo común: necesita ${res.plotter ? cm(res.plotter.ancho_necesario_cm) : "?"} cm de ancho.`}
                </p>
                {res.plotter?.entra && (
                  <div className="mt-2">
                    <ComoImprimir formato="plotter" anchoCm={res.plotter.ancho_cm} altoCm={res.plotter.alto_cm} />
                  </div>
                )}
              </div>
            </div>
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
