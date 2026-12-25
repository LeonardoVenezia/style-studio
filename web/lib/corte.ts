import { API_URL } from "@/lib/api";

export type Familia = "pollera" | "pantalon" | "short" | "remera" | "vestido" | "buzo";

export type Escote = "redondo" | "en_v" | "cuadrado" | "barco";

export const ESCOTES: { id: Escote; nombre: string }[] = [
  { id: "redondo", nombre: "Redondo" },
  { id: "en_v", nombre: "En V" },
  { id: "cuadrado", nombre: "Cuadrado" },
  { id: "barco", nombre: "Barco" },
];

export type CorteRequest = {
  familia: Familia;
  talle: string;
  medidas: Record<string, number>;
  largo?: number;
  largo_manga?: number;
  holgura_cintura?: number;
  holgura_cadera?: number;
  holgura_busto?: number;
  vuelo?: number;
  boca_extra?: number;
  boca_cm?: number;
  cinturilla_cm?: number;
  avisos?: string[];
  margen_costura?: number;
  margen_curva?: number;
  margen_dobladillo?: number;
  cintura?: "rigida" | "elastica";
  pinzas?: "cintura" | "ninguna";
  bolsillos?: "ninguno" | "delantero" | "trasero" | "ambos";
  bolsillo_ancho?: number;
  bolsillo_alto?: number;
  bolsillo_bajo_cintura?: number;
  bolsillo_tipo?: "parche" | "vivo";
  bolsillo_boca?: number;
  pinzas_ubicacion?: "repartidas" | "al_centro" | "al_costado";
  escote?: Escote;
  escote_cm?: number;
};

export type Armado = {
  piezas: string[];
  materiales: string[];
  pasos: string[];
  notas: string[];
  marcado?: string[];
  tela_m: number;
};

export type Plotter = {
  ancho_cm: number;
  alto_cm: number;
  rollo_cm: number | null;
  entra: boolean;
  ancho_necesario_cm: number;
  giradas: string[];
};

export type CorteResumen = {
  familia: Familia;
  talle: string;
  piezas: string[];
  paginas_a4: number;
  plotter: Plotter;
  warnings: string[];
  svg: string;
};

export const TALLES = ["XS", "S", "M", "L", "XL", "2XL", "3XL"];

export const PRENDAS: { id: Familia; nombre: string; detalle: string; largo?: [number, number] }[] = [
  { id: "pollera", nombre: "Pollera recta", detalle: "Con pinzas y cinturilla", largo: [30, 110] },
  { id: "pantalon", nombre: "Pantalón clásico", detalle: "Con tiro, pinzas y bragueta" },
  { id: "short", nombre: "Short", detalle: "Tiro bajo, boca de muslo y cintura elástica", largo: [30, 70] },
  { id: "remera", nombre: "Remera de punto", detalle: "Manga corta, cuello redondo", largo: [40, 90] },
  { id: "vestido", nombre: "Vestido", detalle: "Cuerpo y falda unidos en la cintura", largo: [35, 110] },
  { id: "buzo", nombre: "Buzo", detalle: "Cuello redondo, puños y cinturilla de punto" },
];

// Nombre y rango de cada campo que el molde rechaza, para no contestar "algo está mal".
const CAMPOS: Record<string, string> = {
  cinturilla_cm: "El ancho de cinturilla va de 2 a 8 cm (terminada).",
  boca_cm:
    "La boca de la pierna va de 10 a 60 cm. El molde la ajusta al máximo que puede y te lo avisa.",
  largo: "El largo de la prenda va de 30 a 110 cm.",
  largo_manga: "El largo de manga va de 20 a 75 cm.",
  escote_cm: "La profundidad del escote va de 1 a 40 cm.",
  margen_costura: "El margen de costura va de 0 a 5 cm.",
  margen_curva: "El margen de curvas va de 0 a 5 cm.",
  margen_dobladillo: "El margen de dobladillo va de 0 a 10 cm.",
  holgura_cadera: "La holgura de cadera va de 0 a 20 cm.",
  holgura_busto: "La holgura de busto va de 0 a 40 cm.",
  talle: "Ese talle no existe. Los que hay: XS, S, M, L, XL, 2XL y 3XL.",
};

async function mensajeError(r: Response): Promise<string> {
  if (r.status === 429) return "Hiciste muchos pedidos seguidos. Esperá un momento y probá de nuevo.";
  if (r.status === 422) {
    let detalle: unknown = null;
    try {
      detalle = (await r.json()).detail;
    } catch {}
    if (typeof detalle === "string" && detalle.includes("invalido"))
      return "Esas medidas no encajan entre sí (por ejemplo, una cadera muy distinta de la cintura). Revisalas o probá con las del talle.";
    // El detalle de FastAPI trae el campo que falló: se nombra, no se dice "algo".
    if (Array.isArray(detalle)) {
      for (const item of detalle) {
        const loc = (item as { loc?: unknown[] }).loc;
        const campo = Array.isArray(loc) ? String(loc[loc.length - 1]) : "";
        if (CAMPOS[campo]) return CAMPOS[campo];
        if (campo === "medidas") return "Alguna medida del cuerpo está fuera de rango. Revisá los números.";
      }
    }
    return "Alguna medida está fuera de rango. Revisá los números.";
  }
  return "No pude armar el patrón ahora. Probá de nuevo en un rato.";
}

async function pedir(path: string, body: CorteRequest): Promise<Response> {
  let r: Response;
  try {
    r = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("No me pude conectar con el servidor.");
  }
  if (!r.ok) throw new Error(await mensajeError(r));
  return r;
}

export async function armarCorte(body: CorteRequest): Promise<CorteResumen> {
  return (await (await pedir("/corte", body)).json()) as CorteResumen;
}

export async function bajarPdf(
  body: CorteRequest,
  formato: "a4" | "plotter" = "a4",
): Promise<void> {
  const consulta = formato === "plotter" ? "?formato=plotter" : "";
  const blob = await (await pedir(`/corte/pdf${consulta}`, body)).blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `corte_${body.familia}_${body.talle}${formato === "plotter" ? "_plotter" : ""}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/** La ficha tecnica del mismo molde: el documento que lee el taller. */
export async function bajarFicha(body: CorteRequest): Promise<void> {
  const blob = await (await pedir("/corte/ficha", body)).blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `ficha_${body.familia}_${body.talle}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export type Brief = Record<string, unknown>;

export type ChatRespuesta = {
  mensaje: string;
  brief: Brief;
  listo: boolean;
  pedido?: CorteRequest;
  resumen?: {
    paginas_a4: number;
    piezas: string[];
    talle: string;
    familia: Familia;
    plotter?: Plotter;
  };
  svg?: string;
  armado?: Armado;
  modelo?: boolean;
  modo?: "ia" | "basico";
  aviso_ia?: string;
};

const CLAVE = "corte_clave_acceso";

/** La clave de acceso habilita el modelo de IA. Viene en el link (?clave=...) y se guarda en el navegador. */
export function leerClave(): string {
  if (typeof window === "undefined") return "";
  const url = new URL(window.location.href);
  const nueva = url.searchParams.get("clave");
  if (nueva) {
    window.localStorage.setItem(CLAVE, nueva);
    url.searchParams.delete("clave");
    window.history.replaceState(null, "", url.pathname + url.search + url.hash);
  }
  return window.localStorage.getItem(CLAVE) ?? "";
}

export function guardarClave(c: string) {
  window.localStorage.setItem(CLAVE, c.trim());
}

export async function chatCorte(mensaje: string, brief: Brief | null): Promise<ChatRespuesta> {
  let r: Response;
  try {
    r = await fetch(`${API_URL}/corte/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(leerClave() ? { "X-Acceso-Chat": leerClave() } : {}) },
      body: JSON.stringify({ mensaje, brief }),
    });
  } catch {
    throw new Error("No me pude conectar con el servidor.");
  }
  if (!r.ok) {
    if (r.status === 429) throw new Error("Hiciste muchos pedidos seguidos. Esperá un momento.");
    throw new Error("No pude entender ese mensaje. ¿Me lo escribís de otra forma?");
  }
  return (await r.json()) as ChatRespuesta;
}
