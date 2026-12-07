"use client";

import { useState } from "react";
import Chat from "./chat";
import Formulario from "./formulario";

export default function Corte() {
  const [modo, setModo] = useState<"chat" | "formulario">("chat");
  return (
    <main className="mx-auto max-w-5xl space-y-4 p-4">
      <h1 className="text-2xl font-semibold">Patrones de corte</h1>
      <div role="tablist" className="flex gap-2">
        {(["chat", "formulario"] as const).map((m) => (
          <button
            key={m}
            role="tab"
            aria-selected={modo === m}
            className={`rounded-lg border border-sage px-4 py-2 ${modo === m ? "bg-sage text-white" : ""}`}
            onClick={() => setModo(m)}
          >
            {m === "chat" ? "Pedirlo por chat" : "Elegir con opciones"}
          </button>
        ))}
      </div>
      {modo === "chat" ? <Chat /> : <Formulario />}
    </main>
  );
}
