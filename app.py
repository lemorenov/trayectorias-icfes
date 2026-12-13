"""
Trayectorias académicas ICFES — app en Streamlit sobre la base integrada (DuckDB).

Uso:
    pip install -r requirements.txt
    streamlit run app.py

Busca icfes_integrado.duckdb (base completa) o icfes_muestra.duckdb (muestra) en la misma carpeta,
o la ruta de la variable de entorno ICFES_DB.
Consulta la base bajo demanda: solo la página que se ve (25 estudiantes) y el estudiante elegido.
"""
import html
import os
import re

import duckdb
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Trayectorias académicas ICFES", layout="wide", initial_sidebar_state="collapsed")

CARPETA = os.path.dirname(os.path.abspath(__file__))
# Usa la base completa si está en la carpeta; si no, la muestra publicada con la app
RUTA_DB = os.environ.get("ICFES_DB") or next(
    (os.path.join(CARPETA, f) for f in ("icfes_integrado.duckdb", "icfes_muestra.duckdb") if os.path.exists(os.path.join(CARPETA, f))),
    os.path.join(CARPETA, "icfes_muestra.duckdb"))
ES_MUESTRA = os.path.basename(RUTA_DB) == "icfes_muestra.duckdb"
KAGGLE = "https://www.kaggle.com/datasets/leonardomorenovargas/icfes-integrado"
POR_PAGINA = 25
ETAPAS = [("SABER9", "Saber 9"), ("SABER11", "Saber 11"), ("SNIES", "SNIES"), ("SABER_PRO", "Saber Pro"), ("SABER_TYT", "Saber TyT")]
COLUMNAS_TABLA = {"ID_ESTUDIANTE": "Estudiante", "SABER9": "Saber 9", "SABER11": "Saber 11", "SNIES": "SNIES",
                  "SABER_PRO": "Pro gen.", "SABER_PRO_ESP": "Pro esp.", "SABER_TYT": "TyT gen.", "SABER_TYT_ESP": "TyT esp.",
                  "N_ETAPAS": "Etapas"}
AREA = {"C_NATURALES": "Ciencias naturales", "LECTURA_CRITICA": "Lectura crítica", "MATEMATICAS": "Matemáticas",
        "SOCIALES_CIUDADANAS": "Sociales y ciudadanas", "INGLES": "Inglés", "LENGUAJE": "Lenguaje",
        "COMPETEN_CIUDADA": "Competencias ciudadanas", "COMUNI_ESCRITA": "Comunicación escrita",
        "RAZONA_CUANTITAT": "Razonamiento cuantitativo", "GLOBAL": "Global"}
CAMPOS_RES = [("PUNT", "Puntaje"), ("PUNT_Z", "Z"), ("DESEM", "Desempeño"), ("PNAL", "Percentil nacional"),
              ("PGREF", "Percentil grupo ref."), ("PNBC", "Percentil NBC")]
GRUPOS = [("Registro", ("PRUEBA", "PERIODO", "ANIO", "SEMESTRE", "PERIODO_ORIGINAL", "ESTU_CONSECUTIVO")),
          ("Variables armonizadas", ("ETNIA_", "OCUP_")), ("Estudiante", ("ESTU_",)), ("Familia y hogar", ("FAMI_",)),
          ("Colegio", ("COLE_",)), ("Institución de educación superior", ("INST_",))]

# ---------------------------------------------------------------- estilos
st.markdown("""<style>
:root{--acc:#1d2bd8;--acc-s:#e8eafd;--ink:#14110f;--mute:#5d6170;--line:#e3e5ec;--panel:#f6f7fa}
.block-container{padding-top:1.6rem;max-width:1500px}
h1{font-size:2.1rem!important;letter-spacing:-.01em}
.stButton>button{min-height:38px;border-radius:9px;padding:0 6px;font-variant-numeric:tabular-nums}
.stButton>button p{font-size:.9rem}
.ficha-cab{display:flex;flex-wrap:wrap;align-items:baseline;gap:10px 18px;margin:0 0 6px}
.ficha-cab .id{font:700 1.35rem/1.2 ui-monospace,Consolas,monospace;color:var(--ink)}
.ficha-cab .meta{color:var(--mute);font-size:.92rem}
.linea{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin:12px 0 4px}
.et{border:1px solid var(--line);border-radius:12px;padding:10px 8px;text-align:center;background:#fff}
.et.on{border-color:var(--acc);box-shadow:inset 0 3px 0 var(--acc)}
.et.off{opacity:.5}
.et b{display:block;font-size:.82rem;color:var(--ink)}
.et strong{display:block;font-size:1.45rem;line-height:1.25;color:var(--ink);font-variant-numeric:tabular-nums}
.et span{display:block;font-size:.76rem;color:var(--mute)}
.et i{display:inline-block;margin-top:4px;font-style:normal;font-size:.7rem;padding:1px 7px;border-radius:99px;background:var(--acc-s);color:var(--acc)}
.nota{font-size:.8rem;color:var(--mute);margin:6px 0 2px}
.sec{font-weight:700;font-size:1rem;margin:18px 0 8px;color:var(--ink)}
table.res{width:100%;border-collapse:collapse;font-size:.92rem}
table.res th{font-weight:600;color:var(--mute);font-size:.78rem;text-align:right;padding:6px 8px;border-bottom:1px solid var(--line)}
table.res td{text-align:right;padding:7px 8px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
table.res th:first-child,table.res td:first-child{text-align:left}
table.res td:first-child{font-weight:600}
table.res tr.tot td{border-top:2px solid var(--ink);font-weight:700}
.tema{text-align:center;line-height:1.2}.tema b{font-size:1rem}.tema span{color:var(--mute)}
.tema small{display:block;color:var(--mute);font-size:.75rem;margin-top:2px}
.lista{border:1px solid var(--line);border-radius:12px;overflow:hidden;margin-top:6px}
.lista .fila{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:14px;padding:9px 14px;border-bottom:1px solid var(--line);align-items:center}
.lista .fila:nth-child(even){background:var(--panel)}.lista .fila:last-child{border-bottom:0}
.lista .l{font-size:.9rem;color:var(--ink);line-height:1.3}
.lista .l code{display:block;font-size:.7rem;color:#8a8fa0;background:none;padding:0;margin-top:2px}
.lista .v{font-weight:600;font-size:.92rem;text-align:right;overflow-wrap:anywhere}
@media(max-width:700px){.lista .fila{grid-template-columns:minmax(0,1fr)}.lista .v{text-align:left}}
.vars{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}
.var{background:var(--panel);border-radius:10px;padding:8px 11px}
.var .l{font-size:.78rem;color:var(--mute);line-height:1.3}
.var .v{font-weight:600;font-size:.95rem;color:var(--ink);overflow-wrap:anywhere;margin-top:2px}
.var code{font-size:.68rem;color:#8a8fa0;background:none;padding:0}
.mat{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:8px}
.vacio{color:var(--mute);padding:30px 0;text-align:center}
@media(max-width:700px){.linea{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>""", unsafe_allow_html=True)

esc = lambda v: html.escape(str(v))


# ---------------------------------------------------------------- base de datos
@st.cache_resource
def conexion():
    return duckdb.connect(RUTA_DB, read_only=True)


def consulta(sql, params=None):
    return conexion().cursor().execute(sql, params or []).df()


@st.cache_data
def columnas(tabla):
    return list(consulta(f"SELECT * FROM {tabla} LIMIT 0").columns)


@st.cache_data
def tipos_trayectoria():
    cols = [e for e, _ in ETAPAS]
    return consulta(f"SELECT {', '.join(cols)}, COUNT(*) AS n FROM trayectoria_academica GROUP BY ALL ORDER BY n DESC")


@st.cache_data
def descripciones():
    try:
        d = consulta('SELECT DISTINCT "Variable", "Descripción" FROM diccionario')
        return dict(zip(d["Variable"], d["Descripción"]))
    except Exception:
        return {}


@st.cache_data(max_entries=500)
def contar(where, params):
    return int(consulta(f"SELECT COUNT(*) AS n FROM trayectoria_academica {where}", list(params))["n"][0])


def miles(n):
    return f"{int(n):,}".replace(",", ".")


def nombre_tipo(f):
    partes = [n for e, n in ETAPAS if f[e]]
    return " → ".join(partes) if partes else "Ninguna"


def es_vacio(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA or str(v) in ("", "nan", "NaT", "None")


def fmt(v):
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) < 1000 else f"{v:,.0f}".replace(",", ".")
    return str(v)[:10] if hasattr(v, "year") else str(v)


# ---------------------------------------------------------------- detalle de un estudiante
def partir(registro):
    """Separa resultados (puntaje, Z, desempeño, percentiles) por área o módulo del resto de variables."""
    res, resto = {}, {}

    def pon(area, campo, v):
        area = {"RAZONA_CUANTITATIVO": "RAZONA_CUANTITAT", "NBC": "GLOBAL"}.get(area, area)
        res.setdefault(area, {})[campo] = v

    for k, v in registro.items():
        if es_vacio(v):
            continue
        if m := re.match(r"^MOD_(.+)_(PUNT_Z|PUNT|DESEM|PNAL|PGREF|PNBC)$", k):
            pon(m[1], m[2], v)
        elif m := re.match(r"^PUNT_(.+?)(_Z)?$", k):
            pon(m[1], "PUNT_Z" if m[2] else "PUNT", v)
        elif m := re.match(r"^(?:NIVEL_)?DESEMP_(.+)$", k):
            pon(m[1], "DESEM", v)
        elif k == "PERCENTIL_NBC":
            pon("GLOBAL", "PNBC", v)
        elif m := re.match(r"^PERCENTIL_(.+)$", k):
            pon(m[1], "PNAL", v)
        else:
            resto[k] = v
    return res, resto


def html_resultados(res, titulo):
    if not res:
        return ""
    areas = sorted(res, key=lambda a: (a == "GLOBAL", AREA.get(a, a)))
    campos = [(c, n) for c, n in CAMPOS_RES if any(c in res[a] for a in areas)]
    cab = "".join(f"<th>{esc(n)}</th>" for _, n in campos)
    filas = "".join(
        f'<tr class="{"tot" if a == "GLOBAL" else ""}"><td>{esc(AREA.get(a, a))}</td>'
        + "".join(f"<td>{esc(fmt(res[a][c])) if c in res[a] else ''}</td>" for c, _ in campos) + "</tr>"
        for a in areas)
    return f'<div class="sec">{esc(titulo)}</div><table class="res"><thead><tr><th>Área / módulo</th>{cab}</tr></thead><tbody>{filas}</tbody></table>'


def html_especificas(df):
    if df is None or not len(df):
        return ""
    cols = [(c, n) for c, n in [("RESULT_PUNTAJE", "Puntaje"), ("RESULT_PUNTAJE_Z", "Z"), ("RESULT_DESEMPENO", "Desempeño")] if c in df]
    filas = "".join(
        f'<tr><td>{esc(r.get("RESULT_NOMBREPRUEBA") or r.get("RESULT_CODIGOPRUEBA") or "Módulo")}</td>'
        + "".join(f"<td>{'' if es_vacio(r.get(c)) else esc(fmt(r.get(c)))}</td>" for c, _ in cols) + "</tr>"
        for r in df.to_dict("records"))
    cab = "".join(f"<th>{esc(n)}</th>" for _, n in cols)
    return f'<div class="sec">Módulos específicos ({len(df)})</div><table class="res"><thead><tr><th>Módulo</th>{cab}</tr></thead><tbody>{filas}</tbody></table>'


def agrupar(resto):
    """{grupo: [(etiqueta, valor, codigo), ...]} en el orden de GRUPOS."""
    desc = descripciones()
    grupos = {}
    for k, v in resto.items():
        if es_vacio(v):
            continue
        g = next((n for n, pre in GRUPOS if k in pre or any(k.startswith(p) for p in pre if p.endswith("_"))), "Otras")
        grupos.setdefault(g, []).append((desc.get(k, k.replace("_", " ").capitalize()), fmt(v), k))
    orden = [n for n, _ in GRUPOS] + ["Otras"]
    return {g: sorted(grupos[g]) for g in orden if g in grupos}


def html_lista(items):
    """Lista limpia de dos columnas: nombre de la variable (y su código) a la izquierda, valor a la derecha."""
    if not items:
        return '<div class="vacio">Ninguna variable coincide con la búsqueda.</div>'
    filas = "".join(f'<div class="fila"><div class="l">{esc(e)}{"" if e == c else f"<code>{esc(c)}</code>"}</div><div class="v">{esc(v)}</div></div>'
                    for e, v, c in items)
    return f'<div class="lista">{filas}</div>'


def demas_variables(resto, clave):
    """Botón para mostrar u ocultar las demás variables; al abrir: pestañas por tema + buscador."""
    grupos = agrupar(resto)
    total = sum(len(v) for v in grupos.values())
    abierto = st.session_state.get(clave, False)
    if st.button(f"{'Ocultar' if abierto else 'Ver'} demás variables ({total})", key=f"btn_{clave}",
                 icon=":material/expand_less:" if abierto else ":material/expand_more:"):
        st.session_state[clave] = not abierto
        st.rerun()
    if not abierto:
        return
    nombres = list(grupos)
    k_idx = f"tema_{clave}"
    idx = st.session_state.get(k_idx, 0) % len(nombres)

    def mover(paso):
        st.session_state[k_idx] = (idx + paso) % len(nombres)

    c1, c2, c3, c4 = st.columns([0.45, 2.4, 0.45, 1.6], vertical_alignment="center")
    c1.button("‹", key=f"ant_{clave}", on_click=mover, args=(-1,), width="stretch", help="Tema anterior")
    g = nombres[idx]
    c2.html(f'<div class="tema"><b>{esc(g)}</b> <span>({len(grupos[g])})</span><small>{idx + 1} de {len(nombres)}</small></div>')
    c3.button("›", key=f"sig_{clave}", on_click=mover, args=(1,), width="stretch", help="Tema siguiente")
    q = c4.text_input("Buscar", key=f"q_{clave}", placeholder="Buscar variable", label_visibility="collapsed").strip().lower()
    if q:          # la búsqueda recorre todos los temas
        items = [(e, v, c) for n in nombres for e, v, c in grupos[n] if q in f"{e} {v} {c}".lower()]
    else:
        items = grupos[g]
    st.html(html_lista(items))


def registro(tabla, consecutivo):
    if es_vacio(consecutivo):
        return None
    df = consulta(f"SELECT * FROM {tabla} WHERE ESTU_CONSECUTIVO = ?", [consecutivo])
    return df.iloc[0].to_dict() if len(df) else None


def registros(tabla, consecutivo):
    if es_vacio(consecutivo):
        return pd.DataFrame()
    return consulta(f"SELECT * FROM {tabla} WHERE ESTU_CONSECUTIVO = ?", [consecutivo])


def mostrar_ficha(id_sel):
    t = consulta("SELECT * FROM trayectoria_academica WHERE ID_ESTUDIANTE = ?", [id_sel]).iloc[0].to_dict()
    d = {"saber9": registro("saber9", t.get("ESTU_CONSECUTIVO_SB9")),
         "saber11": registro("saber11", t.get("ESTU_CONSECUTIVO_SB11")),
         "saberpro": registro("saberpro", t.get("ESTU_CONSECUTIVO_SBPRO")),
         "sabertyt": registro("sabertyt", t.get("ESTU_CONSECUTIVO_SBTYT")),
         "pro_esp": registros("saberpro_especificas", t.get("ESTU_CONSECUTIVO_SBPRO")),
         "tyt_esp": registros("sabertyt_especificas", t.get("ESTU_CONSECUTIVO_SBTYT")),
         "snies": registros("snies_programas", t.get("ESTU_CONSECUTIVO_SB11"))}

    def z(r):
        return f"Z {r['PUNT_GLOBAL_Z']:.2f}" if r and not es_vacio(r.get("PUNT_GLOBAL_Z")) else ""

    caja = {
        "SABER9": ((d["saber9"] or {}).get("PUNT_MATEMATICAS", "✓"), "matemáticas · 2017", ""),
        "SABER11": ((d["saber11"] or {}).get("PUNT_GLOBAL", "✓"), " · ".join(filter(None, [t.get("PERIODO_SB11"), z(d["saber11"])])), ""),
        "SNIES": (len(d["snies"]), "matrícula" if len(d["snies"]) == 1 else "matrículas", ""),
        "SABER_PRO": ((d["saberpro"] or {}).get("PUNT_GLOBAL", "✓"), " · ".join(filter(None, [t.get("PERIODO_SBPRO"), z(d["saberpro"])])),
                      f"{len(d['pro_esp'])} específicos" if len(d["pro_esp"]) else "sin específicos"),
        "SABER_TYT": ((d["sabertyt"] or {}).get("PUNT_GLOBAL", "✓"), " · ".join(filter(None, [t.get("PERIODO_SBTYT"), z(d["sabertyt"])])),
                      f"{len(d['tyt_esp'])} específicos" if len(d["tyt_esp"]) else "sin específicos")}
    etapas = "".join(
        (f'<div class="et on"><b>{esc(n)}</b><strong>{esc(fmt(caja[e][0]))}</strong><span>{esc(caja[e][1])}</span>'
         + (f"<i>{esc(caja[e][2])}</i>" if caja[e][2] else "") + "</div>")
        if t[e] else f'<div class="et off"><b>{esc(n)}</b><strong>—</strong><span>no presentó</span></div>'
        for e, n in ETAPAS)
    st.html(f"""<div class="ficha-cab"><span class="id">{esc(id_sel)}</span>
        <span class="meta">{int(t['N_ETAPAS'])} de 5 etapas · identificador de {esc(t.get('ORIGEN_ID', 'Saber 11'))}</span></div>
        <div class="linea">{etapas}</div>
        <div class="nota">Puntaje principal: matemáticas en Saber 9 (100–500), global en Saber 11 (0–500), Pro (0–300) y TyT (0–200).
        Z = posición frente a quienes presentaron la misma prueba en el mismo periodo.</div>""")

    pruebas = [("Saber 9", d["saber9"], None, "Resultados por área"), ("Saber 11", d["saber11"], None, "Resultados por área"),
               ("Saber Pro", d["saberpro"], d["pro_esp"], "Módulos genéricos"), ("Saber TyT", d["sabertyt"], d["tyt_esp"], "Módulos genéricos")]
    presentes = [p for p in pruebas if p[1] or (p[2] is not None and len(p[2]))]
    nombres = [p[0] for p in presentes] + (["SNIES"] if len(d["snies"]) else [])
    if not nombres:
        st.info("Este estudiante no tiene variables registradas.")
        return
    for tab, nombre in zip(st.tabs(nombres), nombres):
        with tab:
            if nombre == "SNIES":
                desc = descripciones()
                tarjetas = "".join(
                    f'<div class="mat"><div class="sec" style="margin-top:2px">Matrícula {esc(m.get("ORDEN", i + 1))}</div>'
                    + html_lista([(desc.get(k, k), fmt(v), k) for k, v in m.items()
                                  if k not in ("ESTU_CONSECUTIVO", "PRUEBA", "PERIODO", "ANIO", "SEMESTRE", "ORDEN") and not es_vacio(v)])
                    + "</div>" for i, m in enumerate(d["snies"].to_dict("records")))
                st.html(tarjetas)
                continue
            _, reg, esp, titulo = next(p for p in presentes if p[0] == nombre)
            res, resto = partir(reg or {})
            st.html(html_resultados(res, titulo) + html_especificas(esp))
            if resto:
                st.html('<div style="height:10px"></div>')
                demas_variables(resto, f"ver_{nombre}_{id_sel}")


# ---------------------------------------------------------------- paginación tradicional
def ir_a(p):
    st.session_state.pagina = p


def paginador(paginas):
    """‹ 1 … 4 5 6 … N ›  +  ir a una página."""
    actual = st.session_state.pagina
    ventana = sorted({1, paginas, *range(max(1, actual - 1), min(paginas, actual + 1) + 1)})
    items = [("‹", actual - 1, actual == 1, 0.8)]
    previo = 0
    for p in ventana:
        if p - previo > 1:
            items.append(("…", None, True, 0.7))
        items.append((miles(p), p, False, 0.9 + 0.12 * len(miles(p))))
        previo = p
    items += [("›", actual + 1, actual == paginas, 0.8)]
    cols = st.columns([w for *_, w in items] + [1.6], gap="small", vertical_alignment="center")
    for i, (txt, destino, deshab, _) in enumerate(items):
        cols[i].button(txt, key=f"pg_{i}", disabled=deshab or destino is None, on_click=ir_a, args=(destino,),
                       type="primary" if destino == actual and txt not in "‹›" else "secondary", width="stretch")
    st.session_state.ir_a = actual
    cols[-1].number_input("Ir a la página", min_value=1, max_value=paginas, step=1, key="ir_a", label_visibility="collapsed",
                          on_change=lambda: ir_a(int(st.session_state.ir_a)))


# ---------------------------------------------------------------- página
if not os.path.exists(RUTA_DB):
    st.error(f"No encuentro la base {RUTA_DB}. Descarga icfes_integrado.duckdb del notebook 09 (carga) y ponla junto a app.py.")
    st.stop()

st.session_state.setdefault("pagina", 1)
st.session_state.setdefault("id_sel", None)
tipos = tipos_trayectoria()
total = int(tipos["n"].sum())

st.title("Trayectoria académica de los estudiantes")
st.caption(f"{miles(total)} estudiantes de la base integrada ICFES · 1 = presentó la prueba o tiene matrícula, 0 = no · "
           "haz clic en un estudiante para ver sus datos")
if ES_MUESTRA:
    st.info(f"Esta versión en línea usa una **muestra estratificada** de {miles(total)} estudiantes, con todos los tipos de trayectoria "
            f"y todas sus variables. La base completa, con 8.022.538 estudiantes, está disponible en [Kaggle]({KAGGLE}).")

# --- barra de filtros
f1, f2, f3 = st.columns([1.2, 2, 0.8], vertical_alignment="bottom")
buscar = f1.text_input("Buscar estudiante", placeholder="Identificador, p. ej. SB112018…").strip()
opciones = ["Todas las trayectorias"] + [f"{nombre_tipo(f)}  ·  {miles(f.n)}" for _, f in tipos.iterrows()]
eleccion = f2.selectbox("Tipo de trayectoria", opciones)
por_etapa = {}
with f3.popover("Filtros por etapa", width="stretch"):
    campos = [(e, n) for e, n in ETAPAS]
    if "SABER_PRO_ESP" in columnas("trayectoria_academica"):
        campos += [("SABER_PRO_ESP", "Pro específicas"), ("SABER_TYT_ESP", "TyT específicas")]
    for e, n in campos:
        por_etapa[e] = st.segmented_control(n, ["Todos", "Sí", "No"], default="Todos", key=f"f_{e}")

condiciones, params = [], []
if buscar:
    condiciones.append("ID_ESTUDIANTE LIKE ?")
    params.append(f"{buscar}%")
if eleccion != opciones[0]:
    fila = tipos.iloc[opciones.index(eleccion) - 1]
    condiciones += [f"{e} = {int(fila[e])}" for e, _ in ETAPAS]
for e, v in por_etapa.items():
    if v in ("Sí", "No"):
        condiciones.append(f"{e} = {1 if v == 'Sí' else 0}")
where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""

firma = (where, tuple(params))
if st.session_state.get("firma") != firma:          # cambió el filtro: vuelve a la página 1
    st.session_state.firma, st.session_state.pagina = firma, 1

n = contar(where, tuple(params))
paginas = max(1, -(-n // POR_PAGINA))
st.session_state.pagina = min(st.session_state.pagina, paginas)

izq, der = st.columns([1.25, 1], gap="large")
with izq:
    st.markdown(f"**{miles(n)}** estudiantes · página **{miles(st.session_state.pagina)}** de {miles(paginas)}")
    cols_sql = [c for c in COLUMNAS_TABLA if c in columnas("trayectoria_academica")]
    vista = consulta(f"SELECT {', '.join(cols_sql)} FROM trayectoria_academica {where} "
                     f"LIMIT {POR_PAGINA} OFFSET {(st.session_state.pagina - 1) * POR_PAGINA}", params).rename(columns=COLUMNAS_TABLA)
    config = {c: st.column_config.NumberColumn(c, width=62, format="%d") for c in vista.columns if c != "Estudiante"}
    config["Estudiante"] = st.column_config.TextColumn("Estudiante", width=170)
    sel = st.dataframe(vista, hide_index=True, width="stretch", column_config=config,
                       height=min(36 * (len(vista) + 1) + 4, 1840), on_select="rerun", selection_mode="single-cell",
                       key=f"tabla_{st.session_state.pagina}_{hash(firma)}")
    celdas = sel.selection.get("cells", []) if sel else []
    if celdas:
        st.session_state.id_sel = vista.iloc[celdas[0][0]]["Estudiante"]
    elif n == 1 and len(vista):
        st.session_state.id_sel = vista.iloc[0]["Estudiante"]
    if paginas > 1:
        paginador(paginas)

with der:
    if st.session_state.id_sel:
        with st.container(border=True):
            mostrar_ficha(st.session_state.id_sel)
    else:
        st.html('<div class="vacio" style="border:1px dashed #d5d8e2;border-radius:14px;padding:80px 20px">'
                "Haz clic en cualquier fila de la tabla para ver la trayectoria y los datos del estudiante.</div>")
