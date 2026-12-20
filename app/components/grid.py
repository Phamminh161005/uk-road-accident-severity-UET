"""Two renderers for the same 20-km British National Grid cells."""

import math

import numpy as np
import plotly.graph_objects as go

SCALE = ["#ffebbb", "#fca54b", "#d94b0b", "#752109"]


def grid_chart(rows, metric, online):
    values = rows[metric].astype(float)
    ticks = {}
    if metric == "Số vụ":
        maximum = int(values.max())
        levels = [10**i for i in range(len(str(maximum))) if 10**i <= maximum]
        if maximum > 1.6 * levels[-1]:
            levels.append(maximum)
        ticks = {
            "tickvals": np.log10(levels).tolist(),
            "ticktext": [f"{v:,}".replace(",", ".") for v in levels],
        }
        values = np.log10(values)
    labels = rows["Ô"].tolist()
    tips = rows["Chi tiết"].tolist()
    marker = {"color": values, "coloraxis": "coloraxis", "opacity": 0.94}
    common = {
        "customdata": labels,
        "text": tips,
        "hovertemplate": "%{text}<extra></extra>",
        "showlegend": False,
    }
    fig = go.Figure()
    if online:
        lat, lon = [], []
        for row in rows.to_dict("records"):
            for corner in ("sw", "se", "ne", "nw", "sw"):
                lon.append(row[corner + "_lon"])
                lat.append(row[corner + "_lat"])
            lon.append(None)
            lat.append(None)
        fig.add_trace(
            go.Scattermap(
                lat=lat,
                lon=lon,
                mode="lines",
                line={"color": "#65869b", "width": 0.7},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scattermap(
                lat=rows.centre_lat,
                lon=rows.centre_lon,
                mode="markers",
                marker=dict(**marker, size=10),
                **common,
            )
        )
        bounds = rows[["centre_lat", "centre_lon"]]
        centre = (bounds.min() + bounds.max()) / 2
        extent = max(
            1,
            rows.north_cell.max() - rows.north_cell.min() + 1,
            rows.east_cell.max() - rows.east_cell.min() + 1,
        )
        fig.update_layout(
            map={
                "style": "carto-positron",
                "center": {"lat": centre.centre_lat, "lon": centre.centre_lon},
                "zoom": max(3, 9.45 - math.log2(extent)),
            }
        )
    else:
        # Exact grid positions. Heatmap supplies cell borders, scatter handles point selection.
        matrix = rows.assign(shade=values).pivot(
            index="north_cell", columns="east_cell", values="shade"
        )
        matrix = matrix.reindex(
            index=range(int(matrix.index.min()), int(matrix.index.max()) + 1),
            columns=range(int(matrix.columns.min()), int(matrix.columns.max()) + 1),
        )
        fig.add_trace(
            go.Heatmap(
                z=matrix.values,
                x=matrix.columns.tolist(),
                y=matrix.index.tolist(),
                coloraxis="coloraxis",
                xgap=1,
                ygap=1,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=rows.east_cell.tolist(),
                y=rows.north_cell.tolist(),
                mode="markers",
                marker=dict(size=8, **marker),
                **common,
            )
        )
        fig.update_xaxes(
            title="Cột lưới (tây → đông)",
            showgrid=False,
            zeroline=False,
            tickformat="d",
            range=[matrix.columns.min() - 0.7, matrix.columns.max() + 0.7],
            constrain="domain",
        )
        fig.update_yaxes(
            title="Hàng lưới (nam → bắc)",
            showgrid=False,
            zeroline=False,
            tickformat="d",
            range=[matrix.index.min() - 0.7, matrix.index.max() + 0.7],
            scaleanchor="x",
            constrain="domain",
        )
    fig.update_layout(
        height=590,
        separators=",.",
        margin={"t": 10, "b": 15, "l": 10, "r": 10},
        plot_bgcolor="#e9f1f5",
        paper_bgcolor="white",
        clickmode="event+select",
        coloraxis={
            "colorscale": SCALE,
            "cmin": 0,
            "cmax": max(0.01, float(values.max())),
            "colorbar": dict(
                title=metric, orientation="h", thickness=12, y=1.02, yanchor="bottom", **ticks
            ),
        },
    )
    return fig
