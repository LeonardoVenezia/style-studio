from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.corte import ChatRequest, chat_turno
from api.main import app
from engine.corte import Brief
from engine.corte.interprete import interpretar


def turno(texto: str, brief: Brief | None = None) -> dict[str, object]:
    return chat_turno(ChatRequest(mensaje=texto, brief=brief))


def test_pedido_completo_arma_el_molde_y_explica() -> None:
    r = turno("Quiero una pollera corta bien suelta")
    assert r["listo"] is True
    assert r["pedido"]["largo"] == 48.0  # type: ignore[index]
    assert r["pedido"]["holgura_cadera"] == 8.0  # type: ignore[index]
    assert "48" in str(r["mensaje"]) and "hojas A4" in str(r["mensaje"])
    assert str(r["svg"]).startswith("<svg")


def test_sin_prenda_pregunta_y_no_inventa() -> None:
    r = turno("quiero algo cómodo")
    assert r["listo"] is False
    assert "pollera" in str(r["mensaje"])


def test_vestido_es_una_prenda() -> None:
    r = turno("un vestido largo")
    assert r["listo"] is True
    assert r["pedido"]["familia"] == "vestido"  # type: ignore[index]
    assert r["pedido"]["largo"] == 65.0  # type: ignore[index]  # midi: cintura al bajo


def test_short_se_arma_como_short() -> None:
    r = turno("short de jean")
    assert r["listo"] is True
    assert r["pedido"]["familia"] == "short"  # type: ignore[index]
    assert r["pedido"]["cintura"] == "elastica"  # type: ignore[index]
    assert "short" in str(r["mensaje"])
    # Lo que lo hace short y no pantalon acortado queda dicho en el mensaje.
    assert "muslo" in str(r["mensaje"])


def test_pantalon_corto_es_short() -> None:
    r = turno("un pantalon corto talle L")
    assert r["pedido"]["familia"] == "short"  # type: ignore[index]
    assert r["pedido"]["largo"] == 38.0  # type: ignore[index]


def test_conversacion_con_cambios_relativos() -> None:
    r1 = turno("una pollera corta")
    b = Brief.model_validate(r1["brief"])
    r2 = turno("más larga y más suelta", b)
    assert r2["listo"] is True
    assert r2["pedido"]["largo"] == 58.0  # type: ignore[index]
    assert r2["pedido"]["holgura_cadera"] == 6.0  # type: ignore[index]


def test_cambio_de_prenda_resetea_lo_propio_de_la_otra() -> None:
    b = interpretar("pollera mini ajustada talle L")
    b2 = interpretar("mejor una remera", b)
    assert b2.prenda == "remera" and b2.largo is None and b2.ajuste is None
    assert b2.talle == "L"


def test_numeros_de_la_persona() -> None:
    r = turno("pantalón ajustado, cintura 82 y cadera 104, talle M")
    assert r["listo"] is True
    assert r["pedido"]["medidas"] == {"cintura": 82.0, "cadera": 104.0}  # type: ignore[index]
    r = turno("pollera de 55 cm de largo")
    assert r["pedido"]["largo"] == 55.0  # type: ignore[index]
    r = turno("remera con manga de 25 cm")
    assert r["pedido"]["largo_manga"] == 25.0  # type: ignore[index]


def test_medidas_incoherentes_dan_mensaje_claro() -> None:
    r = turno("pollera cintura 74 cadera 150")
    assert r["listo"] is False
    assert "no encajan" in str(r["mensaje"])


def test_ayuda_y_saludo() -> None:
    assert "pollera" in str(turno("hola")["mensaje"])


def test_nunca_inventa_centimetros() -> None:
    """Todo numero del pedido sale de lo escrito o de las tablas de criterios."""
    r = turno("remera crop ajustada manga tres cuartos")
    p = r["pedido"]
    assert p["largo"] == 45.0 and p["holgura_busto"] == 4.0 and p["largo_manga"] == 42.0  # type: ignore[index]


@pytest.mark.parametrize("texto", ["a" * 601, ""])
def test_endpoint_valida_largo(texto: str) -> None:
    assert TestClient(app).post("/corte/chat", json={"mensaje": texto}).status_code == 422


def test_endpoint_chat() -> None:
    c = TestClient(app)
    r = c.post("/corte/chat", json={"mensaje": "una remera suelta manga larga talle L"}).json()
    assert r["listo"] is True
    r2 = c.post("/corte/chat", json={"mensaje": "más corta", "brief": r["brief"]}).json()
    assert r2["pedido"]["largo"] == 55.0


def test_avisos_con_articulo_y_tilde() -> None:
    """Los avisos decian "La pantalon": clave interna sin tilde y genero equivocado."""
    r = turno("un pantalon con pinzas al costado")
    assert "La pantalon" not in str(r["mensaje"])
    assert "El pantalón todavía no elige" in str(r["mensaje"])


def test_short_con_pinzas_avisa_que_no_van() -> None:
    r = turno("un short con pinzas al centro")
    assert "sin pinzas" in str(r["mensaje"])


def test_pinzas_en_pantalon_avisa_una_sola_vez() -> None:
    """Decia dos cosas casi iguales: tipo de pinza y ubicacion de las pinzas."""
    r = turno("un pantalon con pinzas al costado")
    avisos = [linea for linea in str(r["mensaje"]).split("\n") if linea.startswith("•")]
    de_pinzas = [linea for linea in avisos if "pinza" in linea]
    assert len(de_pinzas) == 1, de_pinzas
    assert "ni el tipo ni la ubicación" in de_pinzas[0]


def test_lo_que_el_molde_no_hace_lo_dice() -> None:
    """Cada pedido que el motor no puede cumplir tiene que salir como aviso.

    Antes varios se aceptaban en silencio: se contestaba "listo" y el molde salia
    sin eso. El caso que lo destapo fue "un short con bolsillo", que devolvia el
    short sin bolsillo sin decir nada.
    """
    from api.corte import ChatRequest, chat_turno

    casos = [
        ("un short con cintura rigida", "cintura elástica"),
        ("un pantalon con cierre en el costado", "Correrlo al costado"),
        ("una pollera con forro", "forro todavía no hago"),
        ("una pollera con abertura", "abertura en el bajo"),
        ("un pantalon con bolsillo cargo", "bolsillo cargo"),
        ("un pantalon con bolsillo de plastron", "bolsillo cargo"),
        ("un pantalon con bolsillo con solapa", "bolsillo cargo"),
        ("un vestido con bolsillo", "todavía no lleva bolsillos"),
        ("una remera con bolsillo", "todavía no lleva bolsillos"),
        ("un buzo con bolsillos", "todavía no lleva bolsillos"),
        ("una pollera con cintura alta", "altura de la cintura"),
    ]
    for frase, esperado in casos:
        dicho = chat_turno(ChatRequest(mensaje=frase))["mensaje"]
        assert esperado.lower() in dicho.lower(), (frase, dicho)


def test_el_short_con_bolsillo_lo_hace() -> None:
    """El control del otro lado: lo que si se hace, se hace y se dice."""
    from api.corte import ChatRequest, chat_turno

    dicho = chat_turno(ChatRequest(mensaje="un short con bolsillo de parche adelante"))["mensaje"]
    assert "Bolsillos de parche adelante" in dicho
    assert "todavía no lleva bolsillos" not in dicho


def test_segunda_tanda_de_pedidos_que_el_molde_no_hace() -> None:
    """La auditoria siguio: otros ocho pedidos se aceptaban sin decir nada."""
    from api.corte import ChatRequest, chat_turno

    casos = [
        ("una pollera con cinturilla ancha", "cinturilla va de 4 cm"),
        ("una pollera sin cinturilla", "sin cinturilla todavía no"),
        ("un pantalon con dobladillo ancho", "dobladillo va de 3 cm"),
        ("una pollera con cierre invisible", "invisible todavía no"),
        ("un pantalon con cordón en la cintura", "no lleva cordón"),
        ("una pollera con trabilla", "trabillas"),
        ("una pollera con pliegues", "pliegues y las tablas"),
        ("una pollera con tabla", "pliegues y las tablas"),
        ("un pantalon con bolsillo interior", "metido en la costura"),
        ("un pantalon con bolsillo en la costura", "metido en la costura"),
    ]
    for frase, esperado in casos:
        dicho = chat_turno(ChatRequest(mensaje=frase))["mensaje"]
        assert esperado.lower() in dicho.lower(), (frase, dicho)


def test_el_fruncido_solo_avisa_si_la_cintura_es_rigida() -> None:
    """Con elastica el fruncido es lo que se pide; avisar ahi seria contradecirse."""
    from api.corte import ChatRequest, chat_turno

    con_elastica = chat_turno(
        ChatRequest(mensaje="una pollera con cintura elastica y fruncido")
    )["mensaje"]
    assert "El fruncido lo hago solo con cintura elástica" not in con_elastica
    corto = chat_turno(ChatRequest(mensaje="un short con fruncido"))["mensaje"]
    assert "El fruncido lo hago solo con cintura elástica" not in corto
    con_rigida = chat_turno(ChatRequest(mensaje="una pollera con cintura rigida y fruncido"))[
        "mensaje"
    ]
    assert "El fruncido lo hago solo con cintura elástica" in con_rigida


def test_tercera_tanda_de_pedidos_que_el_molde_no_hace() -> None:
    """Tercera tanda: prendas y piezas que el molde no tiene y se callaban."""
    from api.corte import ChatRequest, chat_turno

    casos = [
        ("un buzo con capucha", "sin capucha"),
        ("una remera con capucha", "sin capucha"),
        ("un buzo con canguro", "bolsillo canguro"),
        ("una pollera con cintura baja", "altura de la cintura"),
        ("una remera con puños", "puños los lleva el buzo"),
        ("una remera con cuello alto", "cuello alto todavía no"),
        ("una remera con manga ranglan", "manga ranglán"),
        ("una remera con canesú", "canesú"),
        ("un pantalon con vista", "vista"),
        ("una pollera con doble tela", "doble tela"),
        ("una pollera con el bajo deshilachado", "deshilachado"),
        ("una pollera plisada", "pliegues y las tablas"),
        ("un pantalon jogger", "jogger"),
        ("un jean", "jean"),
        ("una pollera con ribete en el bajo", "ribete en el borde"),
    ]
    for frase, esperado in casos:
        dicho = chat_turno(ChatRequest(mensaje=frase))["mensaje"]
        assert esperado.lower() in dicho.lower(), (frase, dicho)


def test_el_ribete_no_convierte_el_bolsillo_en_vivo() -> None:
    """"ribete" suelto marcaba el bolsillo como de vivo sin que se pidiera."""
    from api.corte import ChatRequest, chat_turno

    sin_bolsillo = chat_turno(ChatRequest(mensaje="una pollera con ribete en el bajo"))
    assert sin_bolsillo["brief"]["bolsillo_tipo"] is None
    con_vivo = chat_turno(ChatRequest(mensaje="una pollera con bolsillo de ribete"))
    assert con_vivo["brief"]["bolsillo_tipo"] == "vivo"


def test_cuarta_tanda_sinonimos_y_numeros_mal_leidos() -> None:
    """Cuarta tanda: sinonimos que se perdian y un numero que caia en otro lado."""
    from api.corte import ChatRequest, chat_turno

    # "goma" es la cintura elastica en el habla de aca
    for frase in (
        "una pollera con goma en la cintura",
        "un pantalon con goma",
        "una pollera con cintura de elástico",
        "un pantalon con cintura elastizada",
    ):
        assert chat_turno(ChatRequest(mensaje=frase))["brief"]["cintura"] == "elastica", frase

    # "boca de 20 cm" es la boca del pantalon, no la del bolsillo
    pantalon = chat_turno(ChatRequest(mensaje="un pantalon con boca de 20 cm"))
    assert pantalon["brief"]["bolsillo_boca"] is None
    assert pantalon["brief"]["boca_cm"] == 20
    # ...pero con un bolsillo en el pedido, sigue siendo la boca del bolsillo
    vivo = chat_turno(ChatRequest(mensaje="una pollera con bolsillo de vivo de boca 15"))
    assert vivo["brief"]["bolsillo_boca"] == 15

    # al tobillo no es a la rodilla, y en un pantalon no es el piso
    assert chat_turno(ChatRequest(mensaje="una pollera al tobillo"))["brief"]["largo"] == "muy_largo"
    assert chat_turno(ChatRequest(mensaje="un pantalon al tobillo"))["brief"]["largo"] == "largo"
    assert chat_turno(ChatRequest(mensaje="una pollera a la rodilla"))["brief"]["largo"] == "medio"

    # avisos nuevos
    for frase, esperado in (
        ("un pantalon con tiros altos", "altura de la cintura"),
        ("una pollera con pretina ancha", "cinturilla va de 4 cm"),
        ("un vestido con tiras", "tiras finas"),
    ):
        assert esperado.lower() in chat_turno(ChatRequest(mensaje=frase))["mensaje"].lower(), frase


def test_el_pantalon_al_tobillo_avisa_el_despeje() -> None:
    """"al tobillo" en pantalon daba el largo al piso, en silencio."""
    from api.corte import ChatRequest, chat_turno

    dicho = chat_turno(ChatRequest(mensaje="un pantalon al tobillo"))["mensaje"]
    assert "Largo al tobillo: 100 cm de cintura al piso" in dicho
    assert "4 cm más corto" in dicho
    assert "estimación" in dicho
    assert "el que pediste" not in dicho
    # la pollera no cambia: el tobillo ahi es el largo maximo
    pollera = chat_turno(ChatRequest(mensaje="una pollera al tobillo"))["mensaje"]
    assert "Largo maxi" in pollera


def test_el_ancho_de_cinturilla_se_pide_en_cm() -> None:
    """Antes el chat solo sabia decir que la cinturilla va de 4 cm."""
    from api.corte import ChatRequest, chat_turno

    con_6 = chat_turno(ChatRequest(mensaje="una pollera con cinturilla de 6 cm"))
    assert "Cinturilla: 6 cm terminada (12 cm de tela doblada al medio)." in con_6["ajustes"]
    assert con_6["brief"]["cinturilla_cm"] == 6.0
    assert not any("va de 4 cm" in a for a in con_6["no_soportado"])

    # "pretina" es la misma prenda y el numero tambien manda.
    con_5 = chat_turno(ChatRequest(mensaje="un pantalon con pretina de 5"))
    assert con_5["brief"]["cinturilla_cm"] == 5.0
    assert "Cinturilla: 5 cm terminada (10 cm de tela doblada al medio)." in con_5["ajustes"]

    # Sin numero sigue avisando, pero ahora ofrece el rango.
    ancha = chat_turno(ChatRequest(mensaje="una pollera con cinturilla ancha"))
    assert any("decime cuántos cm" in a for a in ancha["no_soportado"])


def test_la_cinturilla_ancha_avisa_que_tapa_el_cierre() -> None:
    """Con 8 cm, del cierre de 15 cm del pantalon quedan 7 cm: se dice, no se acomoda."""
    from api.corte import ChatRequest, chat_turno

    r = chat_turno(ChatRequest(mensaje="un pantalon con cinturilla de 8 cm"))
    aviso = [a for a in r["no_soportado"] if "a la vista" in a]
    assert aviso, r["no_soportado"]
    assert "quedan 7 cm a la vista" in aviso[0]
    assert "No lo cambié" in aviso[0]
    # La pollera, con cierre de 18 cm, no llega al limite.
    pollera = chat_turno(ChatRequest(mensaje="una pollera con cinturilla de 8 cm"))
    assert not any("a la vista" in a for a in pollera["no_soportado"])

    # Fuera de rango: queda en el limite y lo dice.
    fuera = chat_turno(ChatRequest(mensaje="una pollera con cinturilla de 9 cm"))
    # el chat acota al rango del molde y lo dice (un solo aviso)
    assert fuera["brief"]["cinturilla_cm"] == 8.0
    assert any("va de 2 a 8 cm" in a for a in fuera["no_soportado"])


def test_cuarta_tanda_de_pedidos_que_el_molde_no_hace() -> None:
    """Cuarta tanda: siete pedidos mas que se aceptaban en silencio."""
    from api.corte import ChatRequest, chat_turno

    casos = [
        ("una pollera con puntilla en el bajo", "puntilla y el encaje"),
        ("una pollera con encaje", "puntilla y el encaje"),
        ("una pollera con una tabla al costado", "pliegues y las tablas"),
        ("un pantalon con tiros bajos", "altura de la cintura"),
        ("un pantalon con rodillera", "rodillera no la hago"),
        ("un vestido con cinturon", "cinturón no viene"),
        ("un vestido con lazo en la cintura", "lazo no viene"),
        ("un pantalon con cinturilla de velcro", "con velcro no la hago"),
        ("un pantalon con bolsillo de reloj", "todavía no lo hago: te armo el de parche"),
    ]
    for frase, esperado in casos:
        dicho = chat_turno(ChatRequest(mensaje=frase))["mensaje"]
        assert esperado.lower() in dicho.lower(), (frase, dicho)


def test_quinta_tanda_prendas_y_botones() -> None:
    """Quinta tanda: prendas que no estan en el catalogo y botones de mas."""
    from api.corte import ChatRequest, chat_turno

    for frase, nombre in (
        ("un chaleco", "El chaleco no lo hago"),
        ("un mono de lino", "El mono no lo hago"),
        ("una jardinera", "La jardinera no lo hago"),
        ("un pijama", "El pijama no lo hago"),
    ):
        dicho = chat_turno(ChatRequest(mensaje=frase))["mensaje"]
        assert nombre in dicho, (frase, dicho)
        # igual pregunta cual hacer: el pedido no queda sin respuesta ni sin salida
        assert "¿Qué querés que arme" in dicho

    con_botones = chat_turno(ChatRequest(mensaje="una pollera con botones"))["mensaje"]
    assert "varios botones no los hago" in con_botones
    dos = chat_turno(ChatRequest(mensaje="una pollera con dos botones"))["mensaje"]
    assert "varios botones no los hago" in dos
    # uno solo es lo que el molde hace: no se avisa nada
    uno = chat_turno(ChatRequest(mensaje="un pantalon con un boton"))["mensaje"]
    assert "varios botones" not in uno


def test_sexta_tanda_jean_dos_prendas_y_numeros_fuera_de_rango() -> None:
    """El jean es tela antes que prenda, dos prendas se preguntan, y un numero
    fuera de rango se acota en vez de tumbar el pedido."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    # "de jean" es la tela: manda la prenda nombrada.
    assert r("una pollera de jean")["brief"]["prenda"] == "pollera"
    assert r("un buzo de jean")["brief"]["prenda"] == "buzo"
    # un jean solo es un pantalon, y lo avisa
    assert r("un jean")["brief"]["prenda"] == "pantalon"
    assert any("jean" in a for a in r("un jean")["no_soportado"])
    # la campera no se hace: el molde que ofrece es el de la campera, no el del jean
    campera = r("una campera de jean")
    # la campera mas parecida es el buzo (manga larga, cuerpo cerrado), no la remera
    assert campera["brief"]["prenda"] == "buzo"
    assert any("campera" in a.lower() for a in campera["no_soportado"])
    # dos prendas: no elige por orden de aparicion
    dos = r("una pollera y una remera")
    assert dos["brief"]["prenda"] is None
    assert dos["listo"] is False
    assert "decime cuál" in dos["mensaje"]

    # numeros fuera de rango: se acotan y se avisa, no revientan
    largo = r("una pollera con largo de 200 cm")
    assert largo["brief"]["largo_cm"] == 150.0
    assert any("lo dejé en 150 cm" in a for a in largo["no_soportado"])
    # el numero acotado no se atribuye: no dice "el que pediste"
    assert "Largo: 150 cm." in largo["ajustes"]
    assert not any("el que pediste" in a for a in largo["ajustes"])
    manga = r("una remera con manga de 100 cm")
    assert manga["brief"]["manga_cm"] == 80.0
    boca = r("un pantalon con boca de 80 cm")
    assert boca["brief"]["boca_cm"] == 60.0


def test_medidas_fuera_de_lo_razonable_se_acotan_y_se_dicen() -> None:
    """Una cintura de 40 cm no puede salir como molde sin decir que se acoto."""
    from api.corte import ChatRequest, chat_turno

    cintura = chat_turno(ChatRequest(mensaje="una pollera con cintura de 40 cm"))
    assert "usé 50 cm" in cintura["no_soportado"][0]
    assert "cintura 40 cm" in cintura["no_soportado"][0]
    tiro = chat_turno(ChatRequest(mensaje="un pantalon con tiro de 10 cm"))
    assert "usé 15 cm" in tiro["no_soportado"][0]
    # cintura mayor que cadera: se pregunta antes de armar (D097). Si la persona
    # confirma, se arma con la medida tal cual.
    rara = chat_turno(ChatRequest(mensaje="una pollera con cintura de 150 y cadera de 80"))
    assert rara["listo"] is False
    assert "mayor que la cadera" in str(rara["mensaje"])
    confirmado = chat_turno(
        ChatRequest(mensaje="sí, está bien", brief=Brief(**rara["brief"]))  # type: ignore[arg-type]
    )
    assert confirmado["listo"] is True
    assert confirmado["pedido"]["medidas"]["cintura"] == 150.0  # type: ignore[index]
    # una medida normal no avisa nada
    normal = chat_turno(ChatRequest(mensaje="una pollera con cintura de 70 cm"))
    assert not any("fuera de lo razonable" in a for a in normal["no_soportado"])


def test_la_campera_ofrece_el_buzo_y_no_la_remera() -> None:
    """"una campera de jean" ofrecia remera: la campera se parece mas al buzo."""
    from api.corte import ChatRequest, chat_turno

    campera = chat_turno(ChatRequest(mensaje="una campera de jean"))
    assert campera["brief"]["prenda"] == "buzo"
    assert any("campera" in a.lower() for a in campera["no_soportado"])


def test_coherencia_de_la_noche() -> None:
    """Repaso de conjunto: los cambios de la noche no se pisan entre si."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    # el tobillo con numero: el numero de la persona manda y no se avisa el despeje
    con_numero = r("un pantalon al tobillo de 90 cm")
    assert con_numero["brief"]["largo_cm"] == 90.0
    assert not con_numero["no_soportado"]
    assert "Largo al tobillo: 90 cm" in con_numero["ajustes"][0]
    # sin numero: el despeje de 4 cm y su aviso
    sin_numero = r("un pantalon al tobillo")
    assert sin_numero["brief"]["largo_cm"] == 100.0
    assert any("4 cm más corto" in a for a in sin_numero["no_soportado"])

    # cinturilla fuera de rango: un solo aviso, no dos
    fuera = r("una pollera con cinturilla de 20 cm")
    assert len([a for a in fuera["no_soportado"] if "cinturilla" in a.lower()]) == 1
    # y en rango con botones: los dos avisos son de cosas distintas
    dos = r("un pantalon con cinturilla de 8 cm y botones")
    assert any("botones" in a for a in dos["no_soportado"])
    assert any("a la vista" in a for a in dos["no_soportado"])
    # la campera ofrece el buzo y el aviso dice lo mismo
    campera = r("una campera de jean")
    assert campera["brief"]["prenda"] == "buzo"
    assert any("buzo" in a for a in campera["no_soportado"])
    # medidas raras y cinturilla juntas: cada aviso por su lado
    juntas = r("una pollera con cintura de 40 cm y cinturilla de 6 cm")
    assert any("fuera de lo razonable" in a for a in juntas["no_soportado"])
    assert "Cinturilla: 6 cm terminada (12 cm de tela doblada al medio)." in juntas["ajustes"]


def test_un_numero_suelto_en_cm_es_el_largo_y_se_dice() -> None:
    """Un solo numero con cm, sin decir que medida es: se toma como largo y se avisa."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    suelto = r("un pantalon de 90 cm")
    assert suelto["brief"]["largo_cm"] == 90.0
    assert any("como largo de la prenda" in a for a in suelto["no_soportado"])
    # si el numero ya tiene dueno, no se toca
    cintura = r("un pantalon de 90 cm de cintura")
    assert cintura["brief"]["medidas"] == {"cintura": 90.0}
    assert cintura["brief"]["largo_cm"] is None
    explicito = r("una pollera con cintura de 70 y largo de 90")
    assert explicito["brief"]["largo_cm"] == 90.0
    assert explicito["brief"]["medidas"] == {"cintura": 70.0}
    assert not explicito["no_soportado"]
    # sin "cm" el numero es dudoso: se pregunta, no se asume
    dudoso = r("un pantalon 90")
    assert dudoso["brief"]["largo_cm"] is None
    assert any("No sé qué son los 90" in a for a in dudoso["no_soportado"])
    # la cinturilla y los margenes siguen siendo suyos
    assert r("una pollera con cinturilla de 6 cm")["brief"]["largo_cm"] is None
    assert r("una pollera con 3 volados")["brief"]["largo_cm"] is None


def test_octava_tanda_segundas_vueltas() -> None:
    """El brief que vuelve en el turno siguiente: lo que se perdia o se ignoraba."""
    from api.corte import ChatRequest, chat_turno

    def t(mensaje, brief=None):
        return chat_turno(ChatRequest(mensaje=mensaje, brief=brief))

    # "mas corta" sobre un largo escrito en cm mueve el numero, no la etiqueta
    largo = t("un pantalon de 90 cm")
    corta = t("más corta", largo["brief"])
    assert corta["brief"]["largo_cm"] == 85.0
    assert "Largo: 85 cm." in corta["ajustes"]
    assert not any("el que pediste" in a for a in corta["ajustes"])
    assert t("más larga", corta["brief"])["brief"]["largo_cm"] == 90.0

    # "sin bolsillos" apagaba nada: los bolsillos seguian puestos
    con = t("una pollera con bolsillos")
    assert con["brief"]["bolsillos"] == "delantero"
    sin = t("sin bolsillos", con["brief"])
    assert sin["brief"]["bolsillos"] is None

    # "la otra" no dice cual: se pregunta
    otra = t("la otra", t("una pollera midi")["brief"])
    assert any("No sé cuál es" in a for a in otra["no_soportado"])


def test_talla_y_en_talle_son_el_talle() -> None:
    """"talla L" y "en L" se ignoraban: el molde salia en M sin decir nada."""
    from api.corte import ChatRequest, chat_turno

    def talle(frase):
        return chat_turno(ChatRequest(mensaje=frase))["brief"]["talle"]

    assert talle("una pollera talla L") == "L"
    assert talle("una pollera en L") == "L"
    assert talle("una pollera en XL") == "XL"
    # "en lana" no es un talle
    assert talle("un buzo en lana") is None
    # un talle que no existe se sigue diciendo
    r = chat_turno(ChatRequest(mensaje="una pollera talle unico"))
    assert r["brief"]["talle"] == "UNICO"
    assert any("No conozco el talle" in a for a in r["ajustes"])


def test_decima_tanda_unidades_y_articulos() -> None:
    """Metros y pulgadas se pasan a cm con aviso; el error ya no dice "la pantalon"."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    metro = r("un pantalon con largo de 1 metro")
    assert metro["brief"]["largo_cm"] == 100.0
    assert any("1 m como 100 cm" in a for a in metro["no_soportado"])
    suelto = r("un pantalon de 1 metro")
    assert suelto["brief"]["largo_cm"] == 100.0
    assert any("largo de la prenda" in a for a in suelto["no_soportado"])
    pulgadas = r("una pollera con cintura de 28 pulgadas")
    assert pulgadas["brief"]["medidas"] == {"cintura": 71.1}
    assert any("28 pulgadas como 71,1 cm" in a for a in pulgadas["no_soportado"])
    # un solo aviso cuando la conversion ya explica el numero
    una_sola = r("una pollera de 1,5 m")
    assert una_sola["brief"]["largo_cm"] == 150.0
    assert len(una_sola["no_soportado"]) == 1
    # el articulo del error
    roto = r("un pantalon con cintura de 40 cm y cadera de 200 cm")
    assert "el pantalón clásico" in roto["mensaje"]
    assert "la pantalón" not in roto["mensaje"]


def test_undecima_tanda_decimales_reversible_y_dos_cinturas() -> None:
    """La coma decimal no se puede perder (sale un molde diez veces mas grande)."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    # decimales: el numero no cambia de valor
    assert r("un pantalon de 90,5 cm")["brief"]["largo_cm"] == 90.5
    assert r("una pollera con cintura de 72,5")["brief"]["medidas"] == {"cintura": 72.5}
    assert r("una pollera con cintura de 70,5 y cadera de 95,5")["brief"]["medidas"] == {
        "cintura": 70.5,
        "cadera": 95.5,
    }
    assert r("mido 1,70")["brief"]["medidas"] == {"alto": 170.0}
    assert r("un pantalon con largo de 1,05 m")["brief"]["largo_cm"] == 105.0
    # "un metro y medio" es 150 cm, no nada
    y_medio = r("un pantalon de un metro y medio")
    assert y_medio["brief"]["largo_cm"] == 150.0
    # un solo aviso: la conversion y el largo se dicen juntos
    assert len(y_medio["no_soportado"]) == 1
    assert "150 cm" in y_medio["no_soportado"][0]
    # el aviso escribe el numero con coma
    assert any("90,5 cm" in a for a in r("un pantalon de 90,5 cm")["no_soportado"])

    # reversible: se dice que el molde no lo hace
    rev = r("una pollera reversible")
    assert any("reversible se arma distinto" in a for a in rev["no_soportado"])
    # dos cinturas: se pregunta
    dos = r("un pantalon con dos cinturas")
    assert any("dos cinturas" in a and "decime" in a for a in dos["no_soportado"])


def test_duodecima_tanda_tela_y_tope_de_avisos() -> None:
    """El molde no cambia con la tela, y los avisos no se pisan cuando son muchos."""
    from api.corte import ChatRequest, chat_turno

    def r(f):
        return chat_turno(ChatRequest(mensaje=f))

    # tela de punto en un molde de tela plana (y al reves)
    assert any("trazado para tela plana" in a for a in r("una pollera de jersey")["no_soportado"])
    assert any("trazado para tela plana" in a for a in r("un pantalon de punto")["no_soportado"])
    assert any("trazado para tela de punto" in a for a in r("una remera de gabardina")["no_soportado"])
    # las telas que sirven no avisan
    assert not r("una pollera de lino")["no_soportado"]
    assert not r("una remera de algodon")["no_soportado"]
    assert not r("un buzo de frisa")["no_soportado"]

    # seis avisos distintos en un solo pedido, sin pisarse
    muchos = r(
        "una pollera con encaje, puntilla, forro, reversible, con trabillas, con velcro "
        "y con cinturon"
    )
    assert len(muchos["no_soportado"]) == 6
    assert len(set(muchos["no_soportado"])) == 6


# Las seis prendas con una tela que el molde no asume: el aviso tiene que salir
# siempre. El vestido estaba clasificado como tela plana y su hoja pide jersey,
# asi que un vestido de lino entraba sin decir nada.
@pytest.mark.parametrize(
    ("prenda", "tela"),
    [
        ("pollera", "de jersey"),
        ("pantalon", "de punto"),
        ("short", "de jersey"),
        ("remera", "de gabardina"),
        ("buzo", "de lino"),
        ("vestido", "de lino"),
    ],
)
def test_tela_que_no_corresponde_avisa_en_las_seis_prendas(prenda: str, tela: str) -> None:
    r = turno(f"un {prenda} {tela}")
    avisos = [str(a) for a in r["no_soportado"]]  # type: ignore[union-attr]
    assert any("tela" in a for a in avisos), (prenda, tela, avisos)


def test_boca_angosta_se_toma_como_numero_y_lo_declara() -> None:
    r = turno("un pantalon con bolsillos y boca angosta")
    assert r["pedido"]["boca_cm"] == 18.0  # type: ignore[index]
    ajustes = [str(a) for a in r["ajustes"]]  # type: ignore[union-attr]
    assert any("Boca angosta" in a and "18" in a for a in ajustes)


def test_punos_anchos_avisa_que_no_se_hacen() -> None:
    r = turno("un buzo oversize de punto con punos anchos")
    avisos = [str(a) for a in r["no_soportado"]]  # type: ignore[union-attr]
    assert any("puño" in a.lower() for a in avisos)


def test_vestido_largo_con_manga_larga_conserva_el_largo() -> None:
    r = turno("un vestido largo de lino con manga larga y escote en V")
    assert r["pedido"]["largo"] == 65.0  # type: ignore[index]
    ajustes = [str(a) for a in r["ajustes"]]  # type: ignore[union-attr]
    # El largo del vestido es el de la falda, y el aviso lo dice (D109).
    assert any(a.startswith("Falda") and "de cintura al bajo" in a for a in ajustes)


def test_short_nombra_la_cintura_elastica_y_avisa() -> None:
    r = turno("un short de jean con bolsillos traseros")
    ajustes = [str(a) for a in r["ajustes"]]  # type: ignore[union-attr]
    assert any("elástica" in a for a in ajustes)
    avisos = [str(a) for a in r["no_soportado"]]  # type: ignore[union-attr]
    assert any("elástica" in a for a in avisos)


# Una palabra de una parte de la prenda no puede apagar la lectura de otra:
# "manga larga" apagaba el largo de la prenda y "manga corta" el "corta".
@pytest.mark.parametrize(
    ("frase", "largo"),
    [
        ("un vestido largo con manga larga", 65.0),
        ("un vestido corto con manga larga", 45.0),
        ("una remera corta con manga corta", 55.0),
        ("un vestido largo con manga corta", 65.0),
    ],
)
def test_el_largo_de_la_prenda_no_lo_apaga_la_manga(frase: str, largo: float) -> None:
    r = turno(frase)
    assert r["pedido"]["largo"] == largo  # type: ignore[index]


def test_cintura_mayor_que_cadera_pregunta_antes_de_armar() -> None:
    r = turno("una pollera con cintura de 200 cm")
    assert r["listo"] is False
    assert "error de tipeo" in str(r["mensaje"])
    assert r.get("pedido") is None


def test_cintura_mayor_que_cadera_confirmada_arma_tal_cual() -> None:
    primero = turno("una pollera con cintura de 200 cm")
    brief = Brief(**primero["brief"])  # type: ignore[arg-type]
    segundo = turno("sí, está bien", brief)
    assert segundo["listo"] is True
    assert segundo["pedido"]["medidas"]["cintura"] == 150.0  # type: ignore[index]
    assert any("confirmaste" in str(a) for a in segundo["ajustes"])  # type: ignore[union-attr]
