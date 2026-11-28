import matplotlib.pyplot as plt
import numpy as np

# Paleta Dark Slate con acentos luminosos
PALETA = {
    "fondo_card": "#1E293B",    # Mismo tono de las tarjetas de la UI
    "primario": "#38BDF8",      # Azul cielo luminoso
    "secundario": "#FB923C",    # Naranja ámbar vibrante
    "alerta": "#F87171",        # Coral suave para retrasos/real
    "neutro": "#64748B",        # Gris pizarra medio (zonas en 0)
    "texto": "#F8FAFC",         # Blanco hueso de alto contraste
    "subtexto": "#94A3B8",      # Gris azulado para ejes y etiquetas
    "grilla": "#334155",        # Líneas guía sutiles
}


def _estilizar_ejes(ax, titulo, xlabel="", ylabel=""):
    """Aplica estilo dark-slate limpio a cualquier eje de Matplotlib."""
    ax.set_title(titulo, loc="left", fontsize=12, fontweight="bold", color=PALETA["texto"], pad=14)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9.5, color=PALETA["subtexto"], labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9.5, color=PALETA["subtexto"], labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(PALETA["grilla"])
    ax.spines["bottom"].set_color(PALETA["grilla"])
    ax.tick_params(colors=PALETA["subtexto"], labelsize=9)
    ax.set_facecolor(PALETA["fondo_card"])


def plot_ranking_zonas(df_zonas):
    """Preguntas 1 y 2: Zonas con mayor, menor y cero volumen de envíos."""
    df_ord = df_zonas.sort_values("total_envios", ascending=True)
    etiquetas = df_ord["municipio"] + " (" + df_ord["fuente"] + ")"
    colores = [PALETA["neutro"] if v == 0 else PALETA["primario"] for v in df_ord["total_envios"]]

    fig, ax = plt.subplots(figsize=(7.5, 4.4), facecolor=PALETA["fondo_card"])
    bars = ax.barh(etiquetas, df_ord["total_envios"], color=colores, height=0.62, edgecolor="none")

    _estilizar_ejes(ax, "Volumen de Envíos por Zona", xlabel="Cantidad de envíos (Gris = 0 envíos)")
    ax.xaxis.grid(True, linestyle="--", alpha=0.6, color=PALETA["grilla"])
    ax.set_axisbelow(True)

    max_val = df_ord["total_envios"].max() if not df_ord.empty else 1
    ax.set_xlim(0, max(max_val * 1.18, 1))

    for bar, val in zip(bars, df_ord["total_envios"]):
        ax.text(
            val + (max_val * 0.02),
            bar.get_y() + bar.get_height() / 2,
            f"{int(val):,}",
            va="center",
            fontsize=8.5,
            fontweight="bold" if val == 0 else "normal",
            color=PALETA["subtexto"] if val == 0 else PALETA["texto"],
        )

    plt.tight_layout()
    return fig


def plot_matriz_horarios(df_temporal):
    """Pregunta 4: Mapa de calor de días de la semana vs. horas pico."""
    dias_orden = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    pivote = (
        df_temporal.pivot_table(index="dia_nombre", columns="hora", values="total_envios", aggfunc="sum")
        .reindex(dias_orden)
        .fillna(0)
    )

    fig, ax = plt.subplots(figsize=(11, 4.2), facecolor=PALETA["fondo_card"])
    ax.set_facecolor(PALETA["fondo_card"])
    im = ax.imshow(pivote.values, aspect="auto", cmap="YlGnBu")

    ax.set_yticks(np.arange(len(dias_orden)))
    ax.set_yticklabels(dias_orden, fontsize=9.5, color=PALETA["texto"])
    ax.set_xticks(np.arange(24))
    ax.set_xticklabels([f"{h:02d}h" for h in range(24)], fontsize=8.5, color=PALETA["subtexto"])

    # Separadores entre celdas del mismo color que la tarjeta
    ax.set_xticks(np.arange(-0.5, 24, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(dias_orden), 1), minor=True)
    ax.grid(which="minor", color=PALETA["fondo_card"], linestyle="-", linewidth=1.4)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.tick_params(colors=PALETA["subtexto"])

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_title(
        "Concentración Horaria de Despachos por Día de la Semana",
        loc="left",
        fontsize=12,
        fontweight="bold",
        color=PALETA["texto"],
        pad=14,
    )
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=8.5, colors=PALETA["subtexto"])
    cbar.set_label("Total de envíos", fontsize=9, color=PALETA["subtexto"])

    plt.tight_layout()
    return fig


def plot_preparacion_vs_transporte(df_tiempos):
    """Pregunta 6: Desglose de tiempo de preparación vs. tiempo de transporte."""
    etiquetas = df_tiempos["zona"] + "\n(" + df_tiempos["fuente"] + ")"
    fig, ax = plt.subplots(figsize=(7.5, 4.4), facecolor=PALETA["fondo_card"])

    ax.bar(
        etiquetas,
        df_tiempos["preparacion_prom_h"],
        width=0.52,
        label="Preparación (Compra → Transportista)",
        color=PALETA["primario"],
    )
    ax.bar(
        etiquetas,
        df_tiempos["transporte_prom_h"],
        width=0.52,
        bottom=df_tiempos["preparacion_prom_h"],
        label="Transporte (Transportista → Cliente)",
        color=PALETA["secundario"],
    )

    _estilizar_ejes(ax, "Desglose: Preparación vs. Transporte", ylabel="Horas promedio")
    ax.yaxis.grid(True, linestyle="--", alpha=0.6, color=PALETA["grilla"])
    ax.set_axisbelow(True)
    leg = ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.02), ncol=2, fontsize=8.5)
    for text in leg.get_texts():
        text.set_color(PALETA["texto"])

    plt.tight_layout()
    return fig


def plot_eta_vs_real(df_tiempos):
    """Preguntas 5 y 7: Tiempo prometido (ETA) vs. tiempo real."""
    etiquetas = df_tiempos["zona"] + "\n(" + df_tiempos["fuente"] + ")"
    x = np.arange(len(etiquetas))
    ancho = 0.36

    fig, ax = plt.subplots(figsize=(7.5, 4.4), facecolor=PALETA["fondo_card"])
    ax.bar(x - ancho / 2, df_tiempos["eta_estimado_prom_h"], ancho, label="Tiempo Prometido (ETA)", color=PALETA["primario"])
    ax.bar(x + ancho / 2, df_tiempos["duracion_real_prom_h"], ancho, label="Duración Real", color=PALETA["alerta"])

    _estilizar_ejes(ax, "Tiempo Prometido (ETA) vs. Tiempo Real", ylabel="Horas promedio")
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas)
    ax.yaxis.grid(True, linestyle="--", alpha=0.6, color=PALETA["grilla"])
    ax.set_axisbelow(True)
    leg = ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.02), ncol=2, fontsize=8.5)
    for text in leg.get_texts():
        text.set_color(PALETA["texto"])

    plt.tight_layout()
    return fig