"use client";

/**
 * Los pasos para imprimir, según la salida. Son dos cosas distintas: en A4 el
 * molde sale repartido en hojas que hay que recortar y pegar; en plotter es una
 * sola hoja del tamaño del molde, sin nada que unir.
 */
/** Centimetros con coma decimal, como el resto de las medidas de la pantalla. */
const cm = (v: number) => String(v).replace(".", ",");

export default function ComoImprimir({
  formato = "a4",
  anchoCm,
  altoCm,
}: {
  formato?: "a4" | "plotter";
  anchoCm?: number;
  altoCm?: number;
}) {
  if (formato === "plotter") {
    return (
      <details className="rounded-lg border border-sage/30 bg-white p-3">
        <summary className="cursor-pointer font-medium">Cómo imprimir la hoja del plotter</summary>
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>
            Una sola hoja{anchoCm && altoCm ? ` de ${cm(anchoCm)} x ${cm(altoCm)} cm` : ""}: imprimila al 100 %
            (tamaño real). Si el visor dice «ajustar a la página», desactivalo.
          </li>
          <li>
            El cuadro de control de 5 × 5 cm está arriba a la izquierda, junto al texto con la prenda y el
            talle: tiene que dar 5 × 5 cm.
          </li>
          <li>El PDF ya viene con la página del tamaño de la hoja: no se recorta ni se pega nada.</li>
        </ol>
      </details>
    );
  }
  return (
    <details className="rounded-lg border border-sage/30 bg-white p-3">
      <summary className="cursor-pointer font-medium">Cómo imprimir y unir las hojas</summary>
      <ol className="mt-2 list-decimal space-y-1 pl-5">
        <li>Imprimí en A4 al 100 % (tamaño real). Si el visor dice «ajustar a la página», desactivalo.</li>
        <li>Medí el cuadrado de control de la hoja 1: tiene que dar 5 × 5 cm. Si no da, no está al 100 %.</li>
        <li>Recortá el margen de arriba y el de la izquierda de cada hoja.</li>
        <li>Pegá las hojas en orden, de izquierda a derecha y de arriba abajo, haciendo coincidir los bordes.</li>
      </ol>
    </details>
  );
}
