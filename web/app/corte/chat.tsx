"use client";

import { useEffect, useRef, useState } from "react";
import { bajarPdf, chatCorte, type Brief, type CorteRequest } from "@/lib/corte";

type Mensaje = { rol: "persona" | "asistente"; texto: string };

const SUGERENCIAS = [
  "Una pollera corta y suelta",
  "Remera oversize con manga larga, talle L",
  "Pantalón tobillero ajustado",
];

const SALUDO =
  "Hola. Contame qué querés y te armo el molde para imprimir: una pollera, un pantalón o una remera. " +
  "Decime cómo la querés (largo, ajuste, manga) y tu talle o tus medidas.";

export default function Chat() {
  const [mensajes, setMensajes] = useState<Mensaje[]>([{ rol: "asistente", texto: SALUDO }]);
  const [texto, setTexto] = useState("");
  const [brief, setBrief] = useState<Brief | null>(null);
  const [svg, setSvg] = useState("");
  const [pedido, setPedido] = useState<CorteRequest | null>(null);
  const [hojas, setHojas] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fin = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fin.current?.scrollIntoView({ block: "end" });
  }, [mensajes, busy, svg]);

  async function enviar(t: string) {
    const msg = t.trim();
    if (!msg || busy) return;
    setTexto("");
    setError("");
    setMensajes((m) => [...m, { rol: "persona", texto: msg }]);
    setBusy(true);
    try {
      const r = await chatCorte(msg, brief);
      setBrief(r.brief);
      setMensajes((m) => [...m, { rol: "asistente", texto: r.mensaje }]);
      if (r.listo && r.svg && r.pedido) {
        setSvg(r.svg);
        setPedido(r.pedido);
        setHojas(r.resumen?.paginas_a4 ?? 0);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Algo salió mal");
    } finally {
      setBusy(false);
    }
  }

  async function bajar() {
    if (!pedido) return;
    setBusy(true);
    setError("");
    try {
      await bajarPdf(pedido);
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
          {busy && <p className="text-sage">Pensando…</p>}
          {error && (
            <p role="alert" className="text-clay">
              {error}
            </p>
          )}
        </div>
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
            placeholder="Ej.: una pollera midi ajustada"
            value={texto}
            maxLength={600}
            onChange={(e) => setTexto(e.target.value)}
          />
          <button className="rounded-lg bg-sage px-4 text-white disabled:opacity-40" disabled={busy || !texto.trim()}>
            Enviar
          </button>
        </form>
        <div ref={fin} />
      </section>

      <section className="space-y-3">
        {svg ? (
          <>
            <div
              className="overflow-auto rounded-lg border border-sage/30 bg-white p-2 [&_svg]:h-auto [&_svg]:w-full"
              aria-label="Vista previa del molde"
              dangerouslySetInnerHTML={{ __html: svg }}
            />
            <p>
              Se imprime en <strong>{hojas} hojas A4</strong>. Al imprimir, elegí tamaño real (100%, sin “ajustar a la
              página”) y chequeá que el cuadrado de control mida 5 × 5 cm.
            </p>
            <button className="w-full rounded-lg bg-sage px-4 py-3 font-medium text-white disabled:opacity-40" disabled={busy} onClick={bajar}>
              Descargar PDF
            </button>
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
