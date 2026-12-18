"""Export the executed EDA notebook as standalone HTML, with and without source cells.

Run from the repository root: python notebooks/export_eda.py
"""
from html import escape
from pathlib import Path

import mistune
import nbformat

ROOT = Path(__file__).resolve().parents[1]
STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f7f8f6;color:#202c32;font:17px/1.6 system-ui,sans-serif}
.layout{max-width:1280px;margin:auto;display:grid;grid-template-columns:230px minmax(0,1fr);gap:32px;padding:34px 24px}
nav{position:sticky;align-self:start;top:24px;max-height:92vh;overflow:auto;border-left:3px solid #317375;padding:0 14px}
nav a{display:block;text-decoration:none;color:#24565d;padding:5px 0;font-size:14px}nav a:hover{text-decoration:underline}
main{background:white;padding:clamp(18px,4vw,56px);min-width:0;border:1px solid #dae1df}
h1,h2,h3{line-height:1.25;text-wrap:balance}h1{font: bold clamp(29px,4vw,46px)/1.15 Georgia,serif;margin:0 0 20px}
h2{margin:2.4em 0 .7em;padding-top:.5em;border-top:2px solid #306f73;color:#204e53}h3{margin:1.6em 0 .5em}
p{max-width:80ch}figure{margin:18px 0}.zoom{border:0;padding:0;background:white;width:100%;cursor:zoom-in}.zoom:focus-visible{outline:3px solid #317375}dialog{border:1px solid #a9bcbd;width:min(97vw,1500px);max-height:94vh;overflow:auto}dialog button{float:right}dialog img{min-width:700px}dialog::backdrop{background:#122a31ab}img{width:100%;height:auto;display:block}
details{margin:10px 0 16px;border:1px solid #dae1df;border-radius:5px;padding:8px 13px}
summary{cursor:pointer;color:#20585d;font-weight:600} .scroll,pre{overflow:auto}
table{border-collapse:collapse;font-size:14px;margin:10px 0}th,td{padding:5px 10px;border-bottom:1px solid #dce2df;text-align:right}
th{background:#f1f5f4}th:first-child,td:first-child{text-align:left}
.rq-table table{width:100%;min-width:620px;table-layout:fixed;line-height:1.55}
.rq-table th,.rq-table td{text-align:left;vertical-align:top;padding:10px 12px}
.rq-table th:nth-child(1){width:21%}
.rq-table th:nth-child(2){width:34%}
.rq-table tbody tr:nth-child(even){background:#f7f9f8}
.schema-table{width:100%;min-width:780px;table-layout:fixed;line-height:1.45}
.schema-table th,.schema-table td{vertical-align:top;padding:7px 10px}
.schema-table :is(th,td):nth-child(2),.schema-table :is(th,td):nth-child(3),.schema-table :is(th,td):nth-child(6){text-align:left}
.schema-table th:nth-child(1){width:22%}
.schema-table th:nth-child(2){width:32%}
.schema-table th:nth-child(3){width:11%}
.schema-table th:nth-child(4){width:9%}
.schema-table th:nth-child(5){width:10%}
.schema-table td:nth-child(1){font-family:ui-monospace,Consolas,monospace}
.schema-table td{overflow-wrap:anywhere}
.schema-table tbody tr:nth-child(even){background:#f7f9f8}
.missing-table{width:100%;min-width:360px;line-height:1.45}
.missing-table th,.missing-table td{vertical-align:top;padding:7px 10px}
.missing-table td:first-child{font-family:ui-monospace,Consolas,monospace;overflow-wrap:anywhere}
.missing-table tbody tr:nth-child(even){background:#f7f9f8}
.appendix-table{width:100%;line-height:1.45}
.appendix-table th,.appendix-table td{vertical-align:top;padding:7px 10px}
.appendix-table.cross-table th:nth-child(2),.appendix-table.cross-table td:nth-child(2){text-align:left}
.appendix-table tbody tr:nth-child(even){background:#f7f9f8}
pre{background:#f4f6f5;padding:12px;font-size:13px;line-height:1.5}.pair{display:grid;gap:12px}
@media(min-width:1150px){.pair{grid-template-columns:1fr 1fr}.pair a:focus img,.pair a:hover img{outline:2px solid #317375}}
@media(max-width:850px){.layout{display:block;padding:10px}nav{position:static;max-height:none;margin-bottom:16px}}
@media print{nav{display:none}.layout{display:block;padding:0}main{border:0;padding:0}figure{break-inside:avoid}}
"""
ZOOM = """
<dialog aria-label="Biểu đồ phóng to"><button type="button" autofocus>Đóng</button><img alt=""></dialog>
<script>
const dialog = document.querySelector("dialog");
document.querySelectorAll(".zoom").forEach(button => button.addEventListener("click", () => {
    const source = button.querySelector("img");
    const enlarged = dialog.querySelector("img");
    enlarged.src = source.src;
    enlarged.alt = source.alt;
    dialog.showModal();
}));
dialog.querySelector("button").addEventListener("click", () => dialog.close());
</script>
"""

def render(notebook, show_source=False):
    markdown = mistune.create_markdown(escape=True, plugins=["table"])
    chunks, links = [], []
    appendix = False
    for cell in notebook.cells:
        if cell.cell_type == "markdown":
            content = markdown(cell.source)
            if cell.source.startswith("## "):
                title = cell.source.splitlines()[0][3:]
                anchor = f"section-{len(links)+1}"
                links.append(f'<a href="#{anchor}">{escape(title)}</a>')
                content = content.replace("<h2>", f'<h2 id="{anchor}">', 1)
                appendix = title.startswith("Phụ lục")
            if "rq-summary" in cell.metadata.get("tags", []):
                content = content.replace("<table>", '<div class="scroll rq-table"><table>', 1)
                content = content.replace("</table>", "</table></div>", 1)
            chunks.append(content)
            continue
        if show_source:
            chunks.append(f'<details><summary>Mã phân tích</summary><pre>{escape(cell.source)}</pre></details>')
        images = []
        tables = []
        for output in cell.outputs:
            data = output.get("data", {})
            if "image/png" in data:
                title = escape(output.get("metadata", {}).get("description") or data.get("text/plain","Biểu đồ STATS19"), quote=True)
                uri = "data:image/png;base64," + data["image/png"].replace("\n","")
                images.append(f'<figure><button class="zoom" type="button" aria-label="Phóng to: {title}"><img alt="{title}" src="{uri}" loading="lazy"></button></figure>')
            elif "text/html" in data:
                tables.append(data["text/html"])
            elif output.output_type == "stream":
                chunks.append(f'<p>{escape(output.text.strip())}</p>')
        visuals = "".join(images)
        if "06_hour_x_weekday" in cell.source:
            visuals = '<div class="pair">'+visuals+'</div>'
        table_summary = cell.metadata.get("table_summary")
        if tables:
            opened = ' open' if 'table-open' in cell.metadata.get('tags', []) else ''
            label = escape(table_summary or "Xem bảng số liệu")
            visuals += f'<details{opened}><summary>{label}</summary><div class="scroll">'+''.join(tables)+'</div></details>'
        if appendix and visuals and not table_summary:
            visuals = '<details><summary>Xem chi tiết</summary>'+visuals+'</details>'
        chunks.append(visuals)
    return ('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>'+escape(notebook.cells[0].source.splitlines()[0].removeprefix('# '))+'</title><style>'+STYLE+'</style>'
            '<div class="layout"><nav aria-label="Mục lục"><strong>Mục lục</strong>'+''.join(links)+'</nav>'
            '<main>'+''.join(chunks)+'</main></div>'+ZOOM+'</html>')

if __name__ == "__main__":
    notebook = nbformat.read(ROOT / "notebooks/01_eda.ipynb", as_version=4)
    for filename, source in [("01_eda_ket_qua.html", False), ("01_eda.html", True)]:
        (ROOT / "reports/html" / filename).write_text(render(notebook, source), encoding="utf-8")
