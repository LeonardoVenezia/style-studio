"use client";

import { useEffect, useRef, useState } from "react";
import {
  bajarFicha,
  bajarPdf,
  chatCorte,
  guardarClave,
  leerClave,
  type Armado,
  type Brief,
  type CorteRequest,
  type Plotter,
} from "@/lib/corte";
import ComoImprimir from "./impresion";

type Mensaje = { rol: "persona" | "asistente"; texto: string };

/** Centimetros con coma decimal, como el resto de las medidas de la pantalla. */
const cm = (v: number) => String(v).replace(".", ",");

const SUGERENCIAS = [
  "Una pollera corta y suelta",
  "Remera oversize con manga larga, talle L",
  "Pantalón tobillero ajustado",
  "Pollera trapecio midi",
  "Pantalón pitillo",
  "Un short con cintura elástica",
  "Buzo de frisa talle L",
];

const SALUDO =
  "Hola. Contame qué querés y te armo el molde para imprimir: una pollera, un pantalón, un short, una remera, un vestido o un buzo. " +
  "Decime cómo la querés (largo, ajuste, manga) y tu talle o tus medidas.";

export default function Chat() {
  const [mensajes, setMensajes] = useState<Mensaje[]>([{ rol: "asistente", texto: SALUDO }]);
  const [texto, setTexto] = useState("");
  const [brief, setBrief] = useState<Brief | null>(null);
  const [svg, setSvg] = useState("");
  const [pedido, setPedido] = useState<CorteRequest | null>(null);
  const [armado, setArmado] = useState<Armado | null>(null);
  const [hojas, setHojas] = useState(0);
  const [plotter, setPlotter] = useState<Plotter | null>(null);
  const [modelo, setModelo] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [avisoIa, setAvisoIa] = useState("");
  const [avisoDescarga, setAvisoDescarga] = useState("");
  const [clave, setClave] = useState("");
  const [avisoClave, setAvisoClave] = useState("");
  const [med, setMed] = useState({ cintura: "", cadera: "", busto: "" });
  const fin = useRef<HTMLDivElement>(null);
  const vista = useRef<HTMLElement>(null);

  useEffect(() => {
    leerClave();
  }, []);

  useEffect(() => {
    fin.current?.scrollIntoView({ block: "end" });
  }, [mensajes, busy, svg]);

  // En el celular el molde queda abajo de toda la charla: el boton lo trae a la
  // pantalla sin obligar a scrollear a ciegas. En escritorio ya se ve al costado.
  function verMolde() {
    vista.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function enviar(t: string) {
    const msg = t.trim();
    if (!msg || busy) return;
    setTexto("");
    setError("");
    setAvisoDescarga("");
    setMensajes((m) => [...m, { rol: "persona", texto: msg }]);
    setBusy(true);
    try {
      const r = await chatCorte(msg, brief);
      setBrief(r.brief);
      setModelo(r.modelo ?? false);
      setAvisoIa(r.aviso_ia ?? "");
      setMensajes((m) => [...m, { rol: "asistente", texto: r.mensaje }]);
      if (r.listo && r.svg && r.pedido) {
        setSvg(r.svg);
        setPedido(r.pedido);
        setHojas(r.resumen?.paginas_a4 ?? 0);
        setPlotter(r.resumen?.plotter ?? null);
        setArmado(r.armado ?? null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Algo salió mal");
    } finally {
      setBusy(false);
    }
  }

  /** Las medidas propias se mandan como un mensaje mas: el chat ya sabe leerlas. */
  function enviarMedidas() {
    const partes = Object.entries(med)
      .filter(([, v]) => v.trim())
      .map(([k, v]) => `${k} ${v.trim()}`);
    if (!partes.length) return;
    setMed({ cintura: "", cadera: "", busto: "" });
    enviar(partes.join(", "));
  }

  async function bajar(formato: "a4" | "plotter" | "ficha" = "a4") {
    if (!pedido) return;
    setBusy(true);
    setError("");
    setAvisoDescarga("");
    try {
      if (formato === "ficha") {
        await bajarFicha(pedido);
        setAvisoDescarga(
          "Se descargó la ficha técnica: es lo que lee el taller (medidas por talle, materiales, costuras y control). Los pendientes están en la última página.",
        );
        return;
      }
      await bajarPdf(pedido, formato);
      setAvisoDescarga(
        formato === "plotter"
          ? "Se descargó la hoja del plotter. Imprimila al 100 % (sin escalar, sin «ajustar a la página») y medí el cuadrado de control de 5 x 5 cm de la propia hoja antes de cortar."
          : "Se descargó el PDF. Antes de imprimir todo, medí el cuadrado de la hoja 1.",
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Algo salió mal");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-4 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <section className="flex flex-col gap-3">
        <div className="space-y-3" aria-live="polite">
          {mensajes.map((m, i) => (
            <p
              key={i}
              className={`whitespace-pre-wrap rounded-lg p-3 ${
                m.rol === "persona" ? "ml-8 bg-sage/15" : "mr-8 bg-white"
              }`}
            >
              {m.texto}
            </p>
          ))}
          {avisoIa && (
            <p role="status" className="rounded-lg border border-sand bg-sand/20 p-3 text-sm">
              {avisoIa}
            </p>
          )}
          {busy && <p className="text-sage">Armando el molde…</p>}
          {error && (
            <p role="alert" className="text-clay">
              {error}
            </p>
          )}
        </div>
        {svg && (
          <button
            type="button"
            className="rounded-lg border border-sage px-4 py-3 text-left font-medium md:hidden"
            onClick={verMolde}
          >
            Ver el molde y descargarlo ↓
          </button>
        )}
        {mensajes.length === 1 && (
          <div className="flex flex-wrap gap-2">
            {SUGERENCIAS.map((s) => (
              <button key={s} className="rounded-full border border-sage px-3 py-1 text-sm" onClick={() => enviar(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            enviar(texto);
          }}
        >
          <input
            className="min-w-0 flex-1 rounded-lg border border-sage/50 bg-white p-2"
            aria-label="Tu mensaje"
            placeholder="Ej.: una pollera midi"
            value={texto}
            maxLength={600}
            onChange={(e) => setTexto(e.target.value)}
          />
          <button className="rounded-lg bg-sage px-4 text-white disabled:opacity-40" disabled={busy || !texto.trim()}>
            Enviar
          </button>
        </form>
        <details className="rounded-lg border border-sage/40 bg-white p-3">
          <summary className="cursor-pointer text-sm font-medium">Quiero usar mis medidas (en cm)</summary>
          <p className="mt-2 text-sm">
            Las que no sepas, dejalas vacías. Si ya me pediste una prenda, se recalcula con tus medidas.
          </p>
          <div className="mt-2 grid grid-cols-3 gap-2">
            {(["cintura", "cadera", "busto"] as const).map((k) => (
              <label key={k} className="flex flex-col">
                <span className="text-xs capitalize">{k}</span>
                <input
                  inputMode="decimal"
                  className="w-full rounded-lg border border-sage/50 bg-white p-2"
                  value={med[k]}
                  onChange={(e) => setMed({ ...med, [k]: e.target.value })}
                />
              </label>
            ))}
          </div>
          <button
            type="button"
            className="mt-2 rounded-lg border border-sage px-3 py-2 text-sm disabled:opacity-40"
            disabled={busy || !Object.values(med).some((v) => v.trim())}
            onClick={enviarMedidas}
          >
            Usar estas medidas
          </button>
        </details>
        <div className="text-sm text-sage">
          <p>
            {modelo
              ? "Modo completo: entiendo también pedidos sueltos."
              : "Modo básico: entiendo pedidos con las palabras de siempre («pollera corta», «talle L»)."}
          </p>
          {!modelo && (
            <details className="mt-1">
              <summary className="cursor-pointer underline">Tengo una clave de acceso</summary>
              <p className="mt-2">
                Con clave entiendo pedidos más sueltos («algo fresco para el verano»). La clave te la da quien
                administra el sitio.
              </p>
              <form
                className="mt-2 flex gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!clave.trim()) return;
                  guardarClave(clave);
                  setClave("");
                  setAvisoClave("Clave guardada. Pedime algo suelto y probamos.");
                }}
              >
                <input
                  type="password"
                  className="min-w-0 flex-1 rounded-lg border border-sage/50 bg-white p-2"
                  aria-label="Clave de acceso"
                  placeholder="Clave"
                  value={clave}
                  onChange={(e) => setClave(e.target.value)}
                />
                <button className="rounded-lg border border-sage px-3 disabled:opacity-40" disabled={!clave.trim()}>
                  Activar
                </button>
              </form>
              {avisoClave && <p className="mt-2">{avisoClave}</p>}
            </details>
          )}
        </div>
        <div ref={fin} />
      </section>

      <section className="scroll-mt-4 space-y-3" ref={vista}>
        {svg ? (
          <>
            <div
              className="overflow-auto rounded-lg border border-sage/30 bg-white p-2 [&_svg]:h-auto [&_svg]:w-full"
              aria-label="Vista previa del molde"
              dangerouslySetInnerHTML={{ __html: svg }}
            />
            <div className="space-y-3">
              <div>
                <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={() => bajar("ficha")}>
                  Descargar la ficha técnica (para el taller)
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  El documento que lee quien cose: medidas por talle, plan de corte, materiales, costuras con código
                  y control por paso. Va con el molde.
                </p>
              </div>
              <div>
                <button className="w-full rounded-lg border border-sage px-4 py-3 font-medium text-sage disabled:opacity-40" disabled={busy} onClick={() => bajar()}>
                  Descargar PDF (molde + cómo armarla)
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  Para imprimir en casa y pegar las hojas: trae el molde y la hoja de armado.
                </p>
                <p className="mt-2">
                  Se imprime en <strong>{hojas} hojas A4</strong>.
                </p>
                <div className="mt-2">
                  <ComoImprimir formato="a4" />
                </div>
              </div>
              <div>
                <button
                  className="w-full rounded-lg border border-sage px-4 py-3 font-medium text-sage disabled:opacity-40"
                  disabled={busy || !plotter?.entra}
                  onClick={() => bajar("plotter")}
                >
                  Plotter
                </button>
                <p className="mt-1 text-sm text-ink/70">
                  {plotter?.entra
                    ? `Una sola hoja de ${cm(plotter.ancho_cm)} x ${cm(plotter.alto_cm)} cm, para el taller.`
                    : plotter
                      ? `No entra en un rollo común: necesita ${cm(plotter.ancho_necesario_cm)} cm de ancho.`
                      : "Se habilita cuando hay un molde armado."}
                </p>
                {plotter?.entra && (
                  <div className="mt-2">
                    <ComoImprimir formato="plotter" anchoCm={plotter.ancho_cm} altoCm={plotter.alto_cm} />
                  </div>
                )}
              </div>
            </div>
            <p className="text-sm">
              El PDF es lo que se guarda y lo que se lleva a la mesa de corte. La pantalla no guarda nada: si
              cerrás, se pierde.
            </p>
            {avisoDescarga && (
              <p role="status" className="text-sm">
                {avisoDescarga}
              </p>
            )}
            {armado && (
              <details className="rounded-lg border border-sage/30 bg-white p-3" open>
                <summary className="cursor-pointer font-medium">Cómo armarla</summary>
                <p className="mt-2">
                  <strong>Tela:</strong> unos {armado.tela_m.toFixed(1)} m (estimación, ancho 140 cm).
                </p>
                <p className="mt-2 font-medium">Materiales</p>
                <ul className="list-disc pl-5">
                  {armado.materiales.map((m, i) => (
                    <li key={i}>{m}</li>
                  ))}
                </ul>
                <p className="mt-2 font-medium">Pasos</p>
                <ol className="list-decimal space-y-1 pl-5">
                  {armado.pasos.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ol>
                {armado.marcado && armado.marcado.length > 0 && (
                  <>
                    <p className="mt-2 font-medium">Para marcar en la tela (sin imprimir)</p>
                    <ul className="list-disc pl-5">
                      {armado.marcado.map((m, i) => (
                        <li key={i}>{m}</li>
                      ))}
                    </ul>
                  </>
                )}
                {armado.notas.map((n, i) => (
                  <p key={i} className="mt-2 text-sm">
                    {n}
                  </p>
                ))}
              </details>
            )}
          </>
        ) : (
          <p className="rounded-lg border border-dashed border-sage/50 p-6 text-center">
            Acá vas a ver el molde cuando me cuentes qué querés.
          </p>
        )}
      </section>
    </div>
  );
}
