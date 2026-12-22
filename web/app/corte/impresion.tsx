"use client";

/** Los cuatro pasos para imprimir y unir las hojas, iguales en las dos vistas. */
export default function ComoImprimir() {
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
