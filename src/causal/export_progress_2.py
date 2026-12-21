"""Rebuild historical report drafts in reports/legacy with optional Office libraries."""
import base64
from html import escape

import pandas as pd

from src.config import REPORTS_DIR, ROOT


def main():
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    OUT = REPORTS_DIR / "legacy" / "tien_do_lan_2"
    OUT.mkdir(parents=True, exist_ok=True)
    C = REPORTS_DIR / "causal"
    D = pd.read_csv(C / "did/estimates.csv")
    K = pd.read_csv(C / "robustness/checks.csv")
    A = pd.read_csv(C / "rq1_rq2/arms.csv")
    S = pd.read_csv(C / "rq1_rq2/support.csv")
    f = lambda n: f"{n:.2f}".replace(".", ",")
    base = D.query("scope=='all_roads' and window=='full'")
    names = {"n_ksi_adj":"Số vụ KSI điều chỉnh", "n_collisions":"Số vụ có người thương vong",
             "ksi_rate_adj":"Tỷ lệ KSI điều chỉnh (%)","n_ksi_raw":"Số vụ KSI gốc"}
    results = [[names[r.metric],f(r.w_post),f(r.expected),f(r.did),f"{f(r.low)} đến {f(r.high)}"] for r in base.itertuples()]
    headers = ["Chỉ số theo tháng","Wales sau chính sách","Mức dự kiến","Chênh lệch","KTC 95%"]
    design = 'Ngày 17/9/2023, Wales hạ giới hạn tốc độ mặc định từ 30 xuống 20 dặm/giờ (mph) trên các tuyến đường thuộc diện áp dụng. Câu hỏi nghiên cứu thứ tư (RQ4) là liệu chính sách này có làm thay đổi số vụ tai nạn có người tử vong hoặc bị thương nặng trên toàn Wales hay không. Phân tích tính cả những tuyến được miễn áp dụng và sử dụng số liệu hằng tháng của England làm đối chứng.'
    measure = 'Trong báo cáo này, một vụ được xếp vào nhóm KSI (killed or seriously injured) nếu có ít nhất một người tử vong hoặc bị thương nặng. KSI gốc dựa trên phân loại ban đầu của cảnh sát. Để giảm ảnh hưởng của việc thay đổi cách ghi nhận thương tích, mỗi vụ có người tử vong nhận giá trị 1, còn các vụ khác nhận xác suất được xếp mức nghiêm trọng do Bộ Giao thông Anh (DfT) cung cấp cho từng vụ. Tổng các giá trị trong tháng là số vụ KSI ước tính sau điều chỉnh. Chia tổng này cho số vụ tai nạn có người thương vong được ghi nhận trong cùng tháng sẽ thu được tỷ lệ KSI điều chỉnh.'
    dag = 'Đồ thị có hướng không chu trình (directed acyclic graph, DAG) ở Hình 1 trình bày cơ chế tác động giả định. Việc hạ giới hạn tốc độ có thể làm thay đổi tốc độ di chuyển và tuyến đường người dân lựa chọn. Cả hai thay đổi đều có thể ảnh hưởng đến số vụ nghiêm trọng. Số vụ được ghi nhận còn phụ thuộc vào cách cảnh sát phân loại thương tích ở từng địa bàn và thời điểm. Vì mục tiêu là ước lượng tổng tác động của chính sách, phân tích không kiểm soát các biến trung gian như tốc độ di chuyển sau khi chính sách có hiệu lực.'
    did = 'Phương pháp sai biệt kép (difference-in-differences, DiD) so sánh diễn biến tại Wales với England trong 32 tháng trước và 27 tháng sau chính sách. Tháng 9/2023 được xét riêng vì chính sách có hiệu lực giữa tháng. Đối với số vụ, phân tích lấy số vụ bình quân tháng ở Wales trước chính sách nhân với tỷ số giữa số vụ bình quân tháng ở England sau và trước chính sách. Đối với tỷ lệ KSI, mức dự kiến ở Wales bằng tỷ lệ ban đầu của Wales cộng với mức thay đổi ở England, tính bằng điểm phần trăm. Mỗi tháng có trọng số như nhau.'
    finding = 'Sau khi chính sách có hiệu lực, số vụ KSI điều chỉnh tại Wales bình quân là 94,28 vụ mỗi tháng. Nếu số vụ ở Wales thay đổi cùng tỷ lệ với England, mức dự kiến là 98,80 vụ mỗi tháng. Chênh lệch giữa hai mức là −4,52 vụ/tháng. Khoảng tin cậy 95% xấp xỉ từ −12,23 đến +3,19 vụ/tháng bao gồm cả khả năng giảm và tăng. Vì vậy, kết quả hiện tại chưa đủ để kết luận chính sách làm giảm số vụ KSI trên toàn Wales.'
    assume = 'Đại lượng cần ước lượng là tác động trung bình của can thiệp lên nhóm được can thiệp (average treatment effect on the treated, ATT), ở đây là Wales trong giai đoạn sau chính sách. DoWhy xác định địa bàn và tháng là tập biến điều chỉnh theo DAG đã xây dựng. Tuy nhiên, trong mỗi tổ hợp địa bàn và tháng chỉ quan sát được một trạng thái chính sách. Do đó, để diễn giải chênh lệch số vụ theo nghĩa nhân quả, cần giả định rằng nếu giữ chính sách cũ, số vụ ở Wales sẽ thay đổi cùng tỷ lệ với England.'
    sensitivity = 'Nếu tính giai đoạn trước chính sách từ năm 2022, tức bỏ năm 2021, chênh lệch còn −3,25 vụ/tháng. Khi loại các vụ do lực lượng cảnh sát Dyfed-Powys ghi nhận ở cả hai giai đoạn, chênh lệch là −9,23 vụ/tháng trên phần địa bàn còn lại. Đặt hai mốc chính sách giả trong giai đoạn trước khi triển khai toàn quốc cũng cho chênh lệch −3,21 và +4,40 vụ/tháng. Như vậy, hai địa bàn đã có những giai đoạn chênh nhau vài vụ mỗi tháng ngay cả trước khi chính sách có hiệu lực trên toàn Wales.'
    dag_scope = 'Hình 1 trình bày hai cơ chế giả định qua tốc độ di chuyển và qua lựa chọn tuyến đường, lưu lượng giao thông. Những cơ chế khác, chẳng hạn thay đổi hành vi lái xe ngoài tốc độ hoặc mức độ giám sát, chưa được biểu diễn riêng trong sơ đồ. Ô kết quả là tổng giá trị KSI theo từng vụ sau điều chỉnh từ dữ liệu STATS19 trong mỗi tháng.'
    dag_caption = 'Hình 1. Sơ đồ nhân quả giả định của chính sách 20 mph tại Wales. Ô cam biểu thị can thiệp. Ô xanh lá biểu thị kết quả ước tính từ dữ liệu STATS19. Viền nét đứt đánh dấu số vụ KSI thực tế, là đại lượng chưa được quan sát trực tiếp. Địa bàn và tháng được gộp trong một ô để trình bày. Phân tích dùng hai biến riêng.'
    doc=Document()
    sec=doc.sections[0]
    sec.page_height=Cm(29.7)
    sec.page_width=Cm(21)
    sec.left_margin=sec.right_margin=Cm(2.3)
    sec.top_margin=sec.bottom_margin=Cm(2)
    normal=doc.styles["Normal"]
    normal.font.name="Times New Roman"
    normal.font.size=Pt(12)
    for style_name in ("Normal", "Title", "Heading 1", "Heading 2", "Header", "Footer"):
        doc.styles[style_name].font.color.rgb = RGBColor.from_string("000000")
    title_style = doc.styles["Title"]
    title_style.font.underline = False
    title_properties = title_style.element.get_or_add_pPr()
    title_border = title_properties.find(qn("w:pBdr"))
    if title_border is not None:
        title_properties.remove(title_border)
    normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.line_spacing=1.13
    doc.core_properties.author="Phạm Văn Minh"
    doc.core_properties.title="Báo cáo tiến độ lần hai"
    sec.header.paragraphs[0].text="DỰ ÁN CÔNG NGHỆ     /     STATS19 2021–2025"
    footer=sec.footer.paragraphs[0]
    footer.alignment=2
    footer.add_run("Báo cáo tiến độ lần hai   ·   ")
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    footer._p.append(field)
    h=doc.add_heading
    p=doc.add_paragraph
    def table(cols,rows):
        t=doc.add_table(rows=0,cols=len(cols))
        t.style="Light Shading Accent 1"
        for row in [cols,*rows]:
            for cell,v in zip(t.add_row().cells,row):
                cell.text=str(v)
                for para in cell.paragraphs:
                    para.paragraph_format.space_after=Pt(3)
                    for run in para.runs:
                        run.font.size=Pt(11)
                        run.font.color.rgb=RGBColor.from_string("000000")
    h("Báo cáo tiến độ lần hai",0)
    p("Phạm Văn Minh   ·   Ngày 16/12/2026")
    p("Đề tài: Xây dựng hệ thống trực quan hóa và phân tích các yếu tố ảnh hưởng đến mức độ nghiêm trọng của tai nạn giao thông đường bộ tại Vương quốc Anh")
    h("1. Mục tiêu và công việc đã thực hiện",1)
    p("Báo cáo lần đầu mô tả mức độ nghiêm trọng của các vụ tai nạn trong bộ dữ liệu STATS19. Báo cáo lần này đi sâu vào chính sách tốc độ tại Wales, từ cơ chế tác động giả định đến kết quả so sánh với England. Phần cuối xem xét khả năng sử dụng dữ liệu hiện có để đánh giá tác động của giới hạn tốc độ và điều kiện chiếu sáng ở từng tuyến đường.")
    p(design)
    p(dag)
    p(dag_scope)
    doc.add_picture(str(ROOT/"docs/causal/dag.png"),width=Cm(15.6))
    p(dag_caption)
    doc.add_page_break()
    h("2. Kết quả sơ bộ cho chính sách tại Wales",1)
    p(measure)
    p(did)
    p(finding)
    table(headers,results)
    p("Bảng 1. KTC là khoảng tin cậy xấp xỉ. Các giá trị là trung bình tháng, 10/2023–12/2025. Chênh lệch và hai cận của khoảng tin cậy ở dòng tỷ lệ tính bằng điểm phần trăm. Các dòng còn lại tính bằng vụ/tháng.")
    p("Số vụ KSI điều chỉnh tăng nhẹ so với mức 93,86 vụ/tháng trước chính sách, trong khi tổng số vụ có người thương vong giảm. Do đó tỷ lệ KSI trong số vụ ghi nhận có thể tăng dù số vụ KSI thấp hơn mức dự kiến theo England.")
    h("Điều kiện diễn giải",2)
    p(assume)
    p(sensitivity)
    doc.add_page_break()
    h("3. Khả năng phân tích RQ1 và RQ2",1)
    p("Với đặc điểm đường (RQ1) và điều kiện môi trường (RQ2), bước đầu tiên là kiểm tra xem có đủ vụ tai nạn xảy ra trong các điều kiện tương đồng để so sánh hay không. Đây là một trong các điều kiện cần xem xét trước khi dùng DoubleML để ước lượng tác động trung bình của can thiệp (ATE) hoặc tác động trung bình có điều kiện (CATE), chẳng hạn theo khu vực thành thị và nông thôn.")
    for rq,desc in [("RQ1","So sánh giới hạn 20 và 30 mph"),("RQ2","So sánh nơi có đèn đang sáng và nơi không có đèn khi trời tối")]:
        rows=A.query("rq==@rq").sort_values("arm")
        a,b=rows.ksi_pct
        s=S.query("rq==@rq and area=='all' and minimum==10").iloc[0]
        h(rq+" – "+desc,2)
        group_labels = ("đường 20 mph", "đường 30 mph") if rq=="RQ1" else ("nơi có đèn đường đang sáng", "nơi không có đèn đường")
        p(f"Tỷ lệ KSI điều chỉnh là {f(b)}% ở {group_labels[0]} và {f(a)}% ở {group_labels[1]}. Trong {int(s.eligible):,} vụ thuộc phép so sánh, {f(s.pct)}% thuộc các nhóm có ít nhất 10 vụ ở từng điều kiện so sánh.".replace(f"{int(s.eligible):,}",f"{int(s.eligible):,}".replace(",",".")))
    p("Mỗi nhóm gồm các vụ xảy ra trong cùng năm, cùng quốc gia và có cùng hạng đường, loại đường và loại khu vực (thành thị hoặc nông thôn). RQ2 xét thêm giới hạn tốc độ và khung giờ. Ngưỡng 10 vụ dùng để khảo sát khả năng so sánh. STATS19 chỉ bao gồm các vụ có người thương vong được cảnh sát ghi nhận. Do đó, các tỷ lệ trên mới mô tả sự khác biệt giữa những vụ đã xảy ra. Để đánh giá tác động của việc đổi biển hay lắp đèn, cần biết tuyến nào được can thiệp, thời điểm can thiệp và số vụ theo từng tuyến, kể cả những kỳ không xảy ra vụ nào.")
    h("4. Công việc tiếp theo",1)
    p("RQ1–RQ2 sẽ dùng hồi quy logit phân số để so sánh KSI điều chỉnh giữa các nhóm có xét đặc điểm đường và môi trường. Với RQ3, dự án sẽ dùng XGBoost để dự đoán KSI điều chỉnh cho từng vụ, đánh giá mô hình trên tập kiểm tra và dùng giá trị SHAP để giải thích mức đóng góp của từng biến vào dự đoán. Các kết quả đã kiểm tra sẽ được đưa lên website Streamlit và tổng hợp vào báo cáo cuối kỳ.")
    p("Tài liệu kèm theo: phan_tich_chinh_sach_20_mph.html. Mở tệp bằng trình duyệt để xem DAG, biểu đồ, số liệu và kiểm tra độ nhạy.")
    doc.save(OUT/"bao_cao_tien_do_lan_2.docx")
    def tab(cols,rows):
        return "<table><thead><tr>"+"".join("<th>"+escape(x)+"</th>" for x in cols)+"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+escape(str(x))+"</td>" for x in r)+"</tr>" for r in rows)+"</tbody></table>"
    def img(path,caption):
        return '<figure><img alt="'+caption+'" src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"><figcaption>'+caption+'</figcaption></figure>'
    sections=[]
    def section(title,*items):
        sections.append((title,"".join(v if v.startswith("<") else "<p>"+escape(v)+"</p>" for v in items)))
    section("Câu hỏi nghiên cứu và DAG",design,measure,dag,img(ROOT/"docs/causal/dag.png",dag_caption),dag_scope,assume)
    section("Diễn biến trước chính sách",did,'Trong cách tính sai biệt kép trên thang tuyệt đối, mức thay đổi của nhóm đối chứng được cộng trực tiếp vào mức ban đầu của nhóm can thiệp. Báo cáo dùng cách này cho tỷ lệ KSI và biểu thị mức thay đổi bằng điểm phần trăm. Với số vụ, vì quy mô của England lớn hơn Wales, báo cáo giả định rằng nếu giữ chính sách cũ, số vụ tại Wales sẽ có cùng mức thay đổi theo phần trăm với England. Về cách tính, đây là phép sai biệt kép trên thang tuyệt đối sau khi quy đổi chuỗi số vụ của England về quy mô Wales.','Hệ số quy đổi bằng số vụ bình quân tháng ở Wales trước chính sách chia cho số vụ bình quân tháng ở England trong cùng giai đoạn. Sau đó lấy số vụ của England trong từng tháng nhân với hệ số này. Ví dụ, với số vụ KSI điều chỉnh, hệ số là 93,86 ÷ 1.877,25 ≈ 0,0500. Báo cáo tính hệ số riêng cho từng chỉ số đếm. Việc quy đổi khiến hai chuỗi có cùng mức bình quân trước chính sách. Hình 2 cho thấy chênh lệch giữa chúng biến động ra sao qua các tháng.',img(C/"pretrends/all_roads.png","Hình 2. Wales và England trong 32 tháng trước chính sách. Số vụ ở England được quy đổi về quy mô Wales. Vạch chấm đứng đánh dấu tháng Dyfed-Powys đổi hệ thống ghi nhận."),
    tab(["Khoảng thời gian trước chính sách","Mức thay đổi của chênh lệch theo thời gian (vụ mỗi tháng)"],[["01/2021–08/2023","+0,02"],["01/2022–08/2023","+0,86"],["01/2021–04/2023","−0,40"]]),"Trên toàn bộ 32 tháng, chênh lệch số vụ KSI giữa Wales và England sau quy đổi gần như không tăng hoặc giảm theo thời gian. Khi chỉ xét từ đầu năm 2022, khoảng cách này tăng trung bình 0,86 vụ mỗi tháng. Việc kết quả phụ thuộc vào giai đoạn so sánh làm giảm cơ sở để coi England là đại diện cho diễn biến của Wales nếu giữ chính sách cũ.")
    section("Kết quả sai biệt kép",finding,tab(headers,results),"KTC là khoảng tin cậy xấp xỉ. Số vụ được biểu thị bằng bình quân tháng. Tỷ lệ được tính trong từng tháng rồi lấy trung bình. Chênh lệch tỷ lệ và hai cận của khoảng tin cậy tính bằng điểm phần trăm. Khoảng tin cậy xấp xỉ dùng phương pháp delta và sai số chuẩn Newey–West với độ trễ 3 tháng.",'So với trước chính sách, số vụ KSI điều chỉnh tại Wales tăng nhẹ từ 93,86 lên 94,28 vụ/tháng, trong khi tổng số vụ có người thương vong giảm từ 275,88 xuống 246,44 vụ/tháng. Khi tổng số vụ giảm còn số vụ KSI gần như giữ nguyên, các vụ KSI có thể chiếm tỷ lệ cao hơn trong số vụ được ghi nhận. Mức chênh lệch 4,52 vụ/tháng trả lời một phép so sánh khác. Sau chính sách, Wales có 94,28 vụ KSI/tháng, thấp hơn mức 98,80 vụ/tháng dự kiến theo diễn biến ở England. Tỷ lệ trong bảng là bình quân các tỷ lệ tháng.')
    event=K.query("test=='event'")
    def intervals(frame,labels):
        return tab(["Giai đoạn hoặc phương án","Chênh lệch (vụ KSI/tháng)","KTC 95% xấp xỉ"],[[lab,f(r.did),f(r.low)+" đến "+f(r.high)] for r,lab in zip(frame.itertuples(),labels,strict=True)])
    section("Diễn biến sau chính sách",'Mỗi điểm trong Hình 3 dùng cùng hệ số quy đổi, tính từ 32 tháng trước chính sách. Với từng giai đoạn sau chính sách, mức dự kiến của Wales bằng số vụ KSI điều chỉnh bình quân tháng ở England trong chính giai đoạn đó nhân với hệ số quy đổi. Điểm trên hình bằng số vụ bình quân tháng ở Wales trừ mức dự kiến. Chẳng hạn, từ tháng 10/2023 đến tháng 3/2024, Wales có bình quân 80,70 vụ/tháng so với 92,66 vụ/tháng dự kiến, tương ứng chênh lệch −11,97 vụ/tháng khi tính từ số liệu chưa làm tròn.',img(C/"robustness/event.png","Hình 3. Chênh lệch số vụ KSI điều chỉnh so với England theo từng thời kỳ."),intervals(event,["10/2023–03/2024","04/2024–09/2024","10/2024–03/2025","04/2025–09/2025","10/2025–12/2025"]),"Chênh lệch đổi dấu trong 04–09/2025. Kỳ cuối chỉ có ba tháng. Khoảng tin cậy được tính riêng cho từng giai đoạn và chưa hiệu chỉnh cho việc thực hiện nhiều phép so sánh.")
    section("Kiểm tra độ nhạy và kết luận",sensitivity,intervals(K.query("test in ['placebo','control']"),["Mốc giả 03/2022","Mốc giả 09/2022","Đối chứng England ngoài London","Đối chứng Scotland"]),"Với mỗi mốc giả, phân tích so sánh 11 tháng trước với 11 tháng sau và loại tháng chứa mốc. Hai đối chứng bổ sung đều cho khoảng tin cậy bao gồm 0. Khi tính cả tháng chuyển tiếp theo ngày hiệu lực, chênh lệch là −5,14 vụ/tháng. Khi dùng KSI gốc, chênh lệch đổi dấu thành +2,98 vụ/tháng.","Kết quả mô tả số vụ có người thương vong được cảnh sát ghi nhận trên toàn Wales. Phân tích chưa xét trực tiếp lưu lượng giao thông hoặc số liệu thời tiết thực đo. Chưa đủ cơ sở quy chênh lệch quan sát được cho chính sách.",'<p>Nguồn dữ liệu và bối cảnh: STATS19 của Bộ Giao thông Anh và <a href="https://www.gov.wales/reported-road-casualties-2023-html">báo cáo thương vong đường bộ của Chính phủ Wales</a>.</p>')
    nav="".join(f'<li><a href="#s{i}">{t}</a></li>' for i,(t,_) in enumerate(sections,1))
    body="".join(f'<section id="s{i}"><h2>{i}. {t}</h2>{v}</section>' for i,(t,v) in enumerate(sections,1))
    (OUT/"phan_tich_chinh_sach_20_mph.html").write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Chính sách 20 mph tại Wales</title><style>body{max-width:960px;margin:3rem auto;padding:0 1.2rem;color:#17373a;font:17px/1.65 system-ui}h1,h2{line-height:1.2}section{margin:3rem 0}a{color:#14615f}img{max-width:100%}figure{margin:1rem 0}table{width:100%;border-collapse:collapse;font-size:.94em}td,th{padding:.55rem;text-align:right;border-bottom:1px solid #becdca}td:first-child,th:first-child{text-align:left}th{background:#e7f2ef}figcaption{font-size:.9em}</style><main><h1>Chính sách 20 mph tại Wales và mức độ nghiêm trọng của tai nạn</h1><p>Phụ lục báo cáo tiến độ lần hai · STATS19, 2021–2025</p><nav><ol>'+nav+'</ol></nav>'+body+'</main></html>',encoding="utf8")


if __name__ == "__main__":
    main()
