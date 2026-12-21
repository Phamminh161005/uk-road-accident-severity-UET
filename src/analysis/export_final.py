"""Rebuild historical report drafts in reports/legacy with optional Office libraries."""

import pandas as pd

from src.config import REPORTS_DIR, ROOT


def main():
    from docx import Document
    from docx.shared import Cm, Pt, RGBColor
    from pptx import Presentation
    from pptx.dml.color import RGBColor as SlideRGB
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches
    from pptx.util import Pt as SlidePt

    R = REPORTS_DIR
    OUT = R / "legacy" / "cuoi_ky"
    OUT.mkdir(parents=True, exist_ok=True)
    DAG = ROOT / "docs/causal/dag.png"
    SHAP = R / "rq3/shap_top10.png"
    EVENT = R / "causal/robustness/event.png"
    NAME = "Phạm Văn Minh"


    def num(value, digits=2):
        return f"{value:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


    def interval(row, lower="lower", upper="upper"):
        return f"{num(row[lower])} đến {num(row[upper])}"


    eda = pd.read_csv(R / "eda/01_by_year.csv")
    summary = eda.iloc[-1]
    assert int(summary.collisions) == 513801
    rq1 = pd.read_csv(R / "rq1/standardized_ksi.csv")
    rq2 = pd.read_csv(R / "rq2/standardized_ksi.csv")
    metrics = pd.read_csv(R / "rq3/metrics.csv")
    rq4 = pd.read_csv(R / "causal/did/estimates.csv")
    a = rq1.query("sample == 'complete' and metric == '20_minus_30_pp'").iloc[0]
    b = rq2.query("sample == 'complete' and area == 'all' and metric == 'lit_minus_no_lighting_pp'").iloc[0]
    bs = rq2.query("sample == 'common_support' and area == 'all' and metric == 'lit_minus_no_lighting_pp'").iloc[0]
    m = metrics.query("model == 'xgboost'").iloc[0]
    w = rq4.query("scope=='all_roads' and window=='full' and metric=='n_ksi_adj'").iloc[0]
    score_names = ["Trung bình tập huấn luyện", "Logit phân số", "XGBoost"]
    report_title = "Phân tích và trực quan hóa mức độ nghiêm trọng của tai nạn giao thông đường bộ tại Great Britain"
    questions = [
        "RQ1. Trong các vụ được ghi nhận, tỷ lệ KSI điều chỉnh trên đường 20 mph khác đường 30 mph bao nhiêu sau khi xét đặc điểm đường, địa bàn và thời gian?",
        "RQ2. Khi trời tối, tỷ lệ KSI điều chỉnh khác nhau thế nào giữa nơi đèn đường đang sáng và nơi không có đèn đường?",
        "RQ3. Các biến nào đóng góp nhiều nhất vào dự đoán KSI điều chỉnh khi được xét đồng thời?",
        "RQ4. Sau chính sách 20 mph, số vụ KSI điều chỉnh mỗi tháng ở Wales thay đổi bao nhiêu so với mức dự kiến theo England?",
    ]

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.35)
    sec.top_margin = sec.bottom_margin = Cm(2)
    for sty in ["Normal", "Title", "Heading 1", "Heading 2", "Caption", "List Bullet"]:
        font = doc.styles[sty].font
        font.name = "Times New Roman"
        font.color.rgb = RGBColor.from_string("000000")
        font.underline = False
    doc.styles["Normal"].font.size = Pt(12)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.14
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    doc.styles["Title"].font.size = Pt(25)
    doc.styles["Heading 1"].font.size = Pt(19)
    doc.styles["Heading 2"].font.size = Pt(14)
    doc.core_properties.title = report_title
    doc.core_properties.author = NAME
    sec.header.paragraphs[0].text = "DỰ ÁN CÔNG NGHỆ   ·   BÁO CÁO CUỐI KỲ"
    footer = sec.footer.paragraphs[0]
    footer.alignment = 2
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    page = OxmlElement("w:fldSimple")
    page.set(qn("w:instr"), "PAGE")
    footer._p.append(page)
    h = doc.add_heading
    p = doc.add_paragraph


    def table(headers, rows):
        t = doc.add_table(rows=0, cols=len(headers))
        t.style = "Table Grid"
        for i, row in enumerate([headers, *rows]):
            cells = t.add_row().cells
            for cell, val in zip(cells, row, strict=True):
                cell.text = str(val)
                for para in cell.paragraphs:
                    para.paragraph_format.space_after = Pt(3)
                    for run in para.runs:
                        run.font.size = Pt(11)
                        run.font.color.rgb = RGBColor.from_string("000000")
                        run.bold = i == 0


    def figure(path, caption, width=14.6):
        doc.add_picture(str(path), width=Cm(width))
        p(caption, style="Caption")


    def page_heading(title):
        doc.add_page_break()
        h(title, 1)


    h("Báo cáo cuối kỳ", 0)
    h(report_title, 1)
    p(f"{NAME} · Dự án công nghệ · Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội")
    h("Tóm tắt", 2)
    p(f"Dự án xây dựng bộ dữ liệu phân tích và website Streamlit từ {num(summary.collisions,0)} vụ tai nạn "
      "có người thương vong được cảnh sát ghi nhận tại England, Wales và Scotland trong giai đoạn 2021–2025. "
      "Bốn câu hỏi nghiên cứu xem xét đặc điểm đường, điều kiện chiếu sáng, khả năng dự đoán mức độ nghiêm trọng "
      "và chính sách giới hạn tốc độ 20 mph tại Wales.")
    p(f"Hồi quy logit phân số cho thấy tỷ lệ KSI điều chỉnh ở mức 20 mph thấp hơn mức 30 mph {num(abs(a.value))} "
      f"điểm phần trăm sau chuẩn hóa. Chênh lệch theo điều kiện chiếu sáng thay đổi khi giới hạn mẫu so sánh. "
      f"XGBoost đạt AP {num(m.adjusted_ap,3)} trên tập năm 2025, cao nhất trong ba mô hình được đánh giá. "
      f"Ước lượng cho Wales là {num(w.did)} vụ KSI điều chỉnh mỗi tháng so với mức dự kiến theo England. "
      "Khoảng tin cậy bao gồm 0, nên dữ liệu hiện tại chưa đủ để kết luận chính sách làm giảm số vụ KSI.")
    h("Câu hỏi nghiên cứu", 2)
    for question in questions:
        p(question, style="List Bullet")

    page_heading("1. Dữ liệu và chỉ số phân tích")
    p("STATS19 do Bộ Giao thông Anh (DfT) công bố. Dự án giải mã các trường theo Data Guide, xử lý giá trị "
      "thiếu và tổng hợp thông tin phương tiện theo mã vụ trước khi nối. Bảng mức vụ dùng cho RQ1–RQ4. "
      "Trang Người thương vong sử dụng bảng mức người và tính tỷ lệ theo mức thương tích của từng người.")
    table(["Bảng đầu vào","Số bản ghi","Đơn vị"],[
        ("Vụ tai nạn (Collisions)",num(summary.collisions,0),"Vụ"),
        ("Phương tiện (Vehicles)",num(summary.vehicles,0),"Phương tiện liên quan"),
        ("Người thương vong (Casualties)",num(summary.casualties,0),"Người"),
    ])
    h("KSI gốc và KSI điều chỉnh",2)
    p("Ở mức vụ, KSI (killed or seriously injured) chỉ vụ có ít nhất một người tử vong hoặc bị thương nặng. "
      "KSI gốc dựa trên mức độ ghi nhận ban đầu. Với KSI điều chỉnh, vụ tử vong nhận giá trị 1. Các vụ còn lại "
      "nhận xác suất được xếp mức nghiêm trọng do DfT cung cấp cho chính vụ đó. Tổng các giá trị là số vụ KSI ước tính. "
      "Chia tổng cho số vụ trong nhóm thu được tỷ lệ KSI điều chỉnh.")
    p(f"Tỷ lệ KSI toàn giai đoạn là {num(100*summary.ksi_rate_raw)}% theo phân loại gốc và "
      f"{num(100*summary.ksi_rate_adj)}% sau điều chỉnh. Dữ liệu chỉ bao gồm các vụ có người thương vong được "
      "cảnh sát ghi nhận. Vì vậy, các tỷ lệ này mô tả mức độ nghiêm trọng trong số vụ đã ghi nhận.")
    table(["Năm","Số vụ","KSI điều chỉnh"],[
        (r.collision_year,num(r.collisions,0),num(100*r.ksi_rate_adj)+"%") for r in eda.iloc[:-1].itertuples()
    ])
    p("Nguồn bảng: STATS19, tổng hợp trong reports/eda/01_by_year.csv.", style="Caption")

    page_heading("2. Đặc điểm đường và điều kiện chiếu sáng")
    p("RQ1 và RQ2 dùng hồi quy logit phân số cho biến KSI điều chỉnh. Tỷ lệ dự đoán của hai nhóm được chuẩn hóa "
      "trên cùng phân bố đặc điểm quan sát được. Khoảng tin cậy (KTC) 95% dùng sai số chuẩn theo cụm lực lượng cảnh sát.")
    h("2.1. Giới hạn tốc độ",2)
    p("Mẫu phân tích gồm các vụ trên đường 20 hoặc 30 mph. Mô hình xét hạng đường, loại đường, giao lộ, khu vực "
      "thành thị hoặc nông thôn, quốc gia, năm, tháng và khung giờ. Có 355.421 vụ thỏa bộ lọc ban đầu.")
    h("2.2. Chiếu sáng khi trời tối",2)
    p("Mẫu phân tích gồm các vụ ở nơi đèn đang sáng hoặc không có đèn đường. Mô hình xét thêm giới hạn tốc độ, "
      "thời tiết và mặt đường, đồng thời cho phép mối liên hệ với chiếu sáng thay đổi theo khu vực. "
      "Có 133.272 vụ thỏa bộ lọc ban đầu.")
    table(["Phân tích","Số vụ","Chênh lệch KSI","KTC 95%"],[
        ("RQ1 · 20 so với 30 mph",num(a.n,0),num(a.value),interval(a)),
        ("RQ2 · Đèn sáng so với không có đèn",num(b.n,0),num(b.value),interval(b)),
        ("RQ2 · Chỉ giữ nhóm đủ vụ ở hai điều kiện",num(bs.n,0),num(bs.value),interval(bs)),
    ])
    p("Chênh lệch và khoảng tin cậy đều tính bằng điểm phần trăm. Kiểm tra độ nhạy giữ nhóm có ít nhất 10 vụ ở mỗi điều kiện.")
    p("RQ1 cho kết quả gần nhau giữa mẫu chính và mẫu đủ vụ so sánh (−1,79 và −1,81 điểm phần trăm). "
      "Ở RQ2, chênh lệch thu hẹp và khoảng tin cậy bao gồm 0 khi giới hạn mẫu. Kết quả tại nông thôn "
      "giữ chiều âm trong cả hai phân tích. Kiểm định tương tác ở mô hình chính cho p = 0,060.")
    p("Các kết quả mô tả mối liên hệ trong những vụ đã xảy ra. Dữ liệu thiếu lịch sử đổi biển, lắp đèn và các kỳ "
      "tuyến không ghi nhận vụ nào. Đây là những thông tin cần bổ sung để đánh giá tác động nhân quả bằng DoubleML.")

    page_heading("3. Dự đoán KSI và vai trò của từng biến")
    p("RQ3 giả định đã biết thông tin cơ bản về hiện trường và phương tiện nhưng chưa xác định mức thương tích. "
      "Các biến về số người thương vong, mức thương tích, cách ghi nhận và mã vụ được loại. "
      "XGBoost dùng hàm mục tiêu logistic với nhãn phân số. Mô hình học từ 2021–2023, chọn số cây và ngưỡng "
      "trên năm 2024, rồi đánh giá trên 101.525 vụ năm 2025.")
    table(["Mô hình","AP","F1","Log-loss"],[
        (name,num(r.adjusted_ap,3),num(r.adjusted_f1,3),num(r.log_loss,3))
        for name,r in zip(score_names,metrics.itertuples(),strict=True)
    ])
    p(f"AP (average precision) tóm tắt chất lượng xếp hạng theo kết quả precision–recall. Đối với nhãn phân số, "
      f"mỗi vụ đóng góp ksi_adj vào phần dương và 1 − ksi_adj vào phần âm. XGBoost đạt AP {num(m.adjusted_ap,3)}. "
      f"KSI dự đoán bình quân là {num(100*m.prediction_mean)}%, thấp hơn mức quan sát {num(100*m.adjusted_ksi_mean)}%.")
    figure(SHAP,"Hình 1. Đóng góp tuyệt đối trung bình của 10 biến đứng đầu, trên thang log-odds.")
    p("TreeSHAP được tính trên 5.000 vụ lấy mẫu từ tập kiểm tra. Số phương tiện liên quan, sự hiện diện của xe máy "
      "và sự hiện diện của xe đạp đứng đầu. Giá trị SHAP mô tả cách mô hình sử dụng biến để dự đoán.")

    page_heading("4. Chính sách giới hạn tốc độ 20 mph tại Wales")
    p("Từ ngày 17/9/2023, Wales hạ giới hạn tốc độ mặc định từ 30 xuống 20 mph trên các tuyến thuộc diện áp dụng. "
      "Can thiệp được xác định theo địa bàn và thời gian. Kết quả chính là số vụ KSI điều chỉnh theo tháng "
      "trên toàn Wales, tính cả các tuyến được miễn. England là nhóm đối chứng dự kiến.")
    figure(DAG,"Hình 2. DAG của RQ4. Ô cam là can thiệp. Ô xanh lá là kết quả ước tính từ STATS19. "
           "Viền nét đứt đánh dấu số vụ KSI thực tế chưa được quan sát trực tiếp.")
    p("Đồ thị có hướng không chu trình (DAG) biểu diễn hai cơ chế giả định qua tốc độ và lựa chọn tuyến. "
      "Địa bàn và tháng được gộp trong hình, nhưng sử dụng riêng trong phân tích. Cách ghi nhận thương tích "
      "ảnh hưởng đến kết quả đo được. DoWhy tìm tập điều chỉnh gồm địa bàn và tháng, với 0/118 tổ hợp có cả hai "
      "trạng thái chính sách. Ước lượng DiD dựa vào diễn biến theo thời gian và giả định về đối chứng.")
    h("Cách ước lượng",2)
    p("Sai biệt kép (DiD) dùng 32 tháng trước và 27 tháng sau, tách tháng 9/2023. Với số vụ, mức dự kiến bằng "
      "bình quân tháng của Wales trước chính sách nhân với tỷ số giữa bình quân tháng sau và trước ở England. "
      "Với tỷ lệ KSI, mức dự kiến bằng tỷ lệ trước chính sách của Wales cộng chênh lệch của England theo điểm phần trăm.")
    table(["Chỉ số bình quân tháng","Wales sau","Mức dự kiến","Sai biệt","KTC 95% xấp xỉ"],[
        (label,num(r.w_post),num(r.expected),num(r.did),interval(r,"low","high"))
        for metric,label in [("n_ksi_adj","Số vụ KSI điều chỉnh"),("n_collisions","Số vụ có người thương vong"),
                             ("ksi_rate_adj","Tỷ lệ KSI điều chỉnh (%)")]
        for _,r in rq4.query("scope=='all_roads' and window=='full' and metric==@metric").iterrows()
    ])
    p("Chênh lệch của dòng tỷ lệ tính bằng điểm phần trăm. Các dòng số đếm tính bằng vụ/tháng.")

    page_heading("5. Độ tin cậy của kết quả và sản phẩm bàn giao")
    p(f"Số vụ KSI điều chỉnh tại Wales đạt {num(w.w_post)} vụ/tháng sau chính sách, so với mức dự kiến "
      f"{num(w.expected)}. Chênh lệch {num(w.did)} có KTC 95% xấp xỉ từ {interval(w,'low','high')} vụ/tháng. "
      "KTC dùng phương pháp delta và sai số chuẩn Newey–West. Diễn giải nhân quả cần giả định rằng nếu giữ chính sách cũ, "
      "số vụ ở Wales sẽ thay đổi cùng tỷ lệ với England.")
    figure(EVENT,"Hình 3. Chênh lệch số vụ KSI điều chỉnh theo từng thời kỳ sau chính sách.",width=13.3)
    p("Xu hướng trước can thiệp nhạy với thời kỳ được chọn. Mốc giả trước triển khai toàn quốc cho chênh lệch "
      "−3,21 và +4,40 vụ/tháng. England ngoài London và Scotland cũng cho ước lượng âm với KTC chứa 0. "
      "Khi sử dụng KSI gốc, chênh lệch đổi dấu thành +2,98 vụ/tháng. Bằng chứng hiện tại chưa đủ để "
      "khẳng định chính sách làm giảm số vụ KSI trên toàn Wales.")
    h("Website và khả năng tái lập",2)
    p("Website Streamlit có bảy trang, từ Giới thiệu đến Kết quả nghiên cứu. Web đọc các bảng tổng hợp, "
      "không cần tải dữ liệu mức vụ khi trình bày. Có thể chạy tại máy bằng python -m streamlit run app/Home.py. "
      "Bộ bàn giao gồm mã nguồn, notebook EDA, bảng kết quả, báo cáo và slide. Website chưa được triển khai lên hosting.")
    h("Kết luận",2)
    p("Dự án lượng hóa các mối liên hệ theo đặc điểm đường và chiếu sáng, đánh giá khả năng dự đoán KSI, "
      "đồng thời kiểm tra giới hạn của phép đối chiếu chính sách tại Wales. Các kết quả cần được đọc theo "
      "đơn vị phân tích, phạm vi dữ liệu và giả định của từng câu hỏi.")

    page_heading("Tài liệu tham khảo và nguồn tái lập")
    references = [
        ("Bộ Giao thông Anh. Road safety open data, Data Guide và tài liệu điều chỉnh mức độ thương tích.",
         "https://www.gov.uk/government/statistical-data-sets/road-safety-open-data"),
        ("Chính phủ Wales. Reported road casualties: 2023. Bối cảnh triển khai 20 mph và chuyển đổi cách ghi nhận.",
         "https://www.gov.wales/reported-road-casualties-2023-html"),
        ("Papke và Wooldridge (1996). Econometric Methods for Fractional Response Variables.",
         "https://www.nber.org/papers/t0147"),
        ("Ngân hàng Thế giới. Impact Evaluation in Practice, chương về sai biệt kép.",
         "https://openknowledge.worldbank.org/handle/10986/25030"),
        ("XGBoost. Tài liệu về hàm mục tiêu và tham số mô hình.",
         "https://xgboost.readthedocs.io/en/stable/parameter.html"),
        ("SHAP. Tài liệu TreeExplainer và các thang đầu ra.",
         "https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html"),
    ]
    for label,url in references:
        p(label)
        p(url)
    table(["Hạng mục","Tệp đối chiếu trong dự án"],[
        ("Dữ liệu và EDA","reports/eda/01_by_year.csv"),
        ("RQ1 và RQ2","reports/rq1/standardized_ksi.csv và reports/rq2/standardized_ksi.csv"),
        ("RQ3","reports/rq3/metrics.csv và reports/rq3/shap_importance.csv"),
        ("RQ4","reports/causal/did/estimates.csv và reports/causal/robustness/checks.csv"),
    ])
    doc.save(OUT/"bao_cao_cuoi_ky.docx")

    prs = Presentation()
    prs.slide_width,prs.slide_height=Inches(13.33),Inches(7.5)
    black=SlideRGB(0,0,0)
    gray=SlideRGB(220,220,220)


    def text(slide, value, x, y, width, height, size, bold=False):
        frame=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(width),Inches(height)).text_frame
        frame.word_wrap=True
        frame.margin_left=frame.margin_right=Inches(0)
        for i,line in enumerate(value.split("\n")):
            para=frame.paragraphs[0] if i==0 else frame.add_paragraph()
            run=para.add_run()
            run.text=line
            run.font.name="Arial"
            run.font.size=SlidePt(size)
            run.font.bold=bold
            run.font.color.rgb=black
            para.space_after=SlidePt(9)


    def slide(title, label):
        item=prs.slides.add_slide(prs.slide_layouts[6])
        text(item,label.upper(),.72,.4,11,.35,13,True)
        text(item,title,.72,.94,11.9,1.35,34,True)
        line=item.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(.72),Inches(6.91),Inches(11.9),Inches(.018))
        line.fill.solid()
        line.fill.fore_color.rgb=gray
        line.line.fill.background()
        text(item,f"STATS19 2021–2025    ·    {len(prs.slides):02}",.72,7.0,11,.3,11)
        return item


    def body(item, lines):
        for i,(heading,desc) in enumerate(lines):
            y=2.0+i*1.45
            text(item,heading,.74,y,11.8,.53,26,True)
            text(item,desc,.74,y+.56,11.8,.83,21)


    def picture(item,path,x,y,width,max_height):
        from PIL import Image
        with Image.open(path) as im:
            ratio=im.width/im.height
        fit=min(width,max_height*ratio)
        item.shapes.add_picture(str(path),Inches(x+(width-fit)/2),Inches(y),width=Inches(fit))


    s=slide("Mức độ nghiêm trọng của tai nạn\ngiao thông đường bộ tại Great Britain","Báo cáo cuối kỳ")
    text(s,"Phân tích STATS19 và đánh giá chính sách 20 mph tại Wales",.74,3.02,11.8,1.1,26)
    text(s,NAME+"\nDự án công nghệ · Trường Đại học Công nghệ",.74,5.14,11.8,1.0,20)
    s=slide("Bốn câu hỏi nghiên cứu","Phạm vi")
    text(s,"RQ1    Đặc điểm đường\nRQ2    Chiếu sáng khi trời tối\nRQ3    Dự đoán KSI và giải thích biến\nRQ4    Chính sách 20 mph tại Wales",.74,2.1,11.8,3.3,27)
    text(s,"England, Wales và Scotland",.74,6.23,11.8,.44,18)
    s=slide("Dữ liệu và KSI điều chỉnh","STATS19")
    body(s,[(f"{num(summary.collisions,0)} vụ có người thương vong","Nối bảng vụ tai nạn, phương tiện và người thương vong theo mã vụ."),
            (f"{num(summary.casualties,0)} người thương vong","Bảng mức người giữ riêng để phân tích thương tích từng người."),
            (f"{num(100*summary.ksi_rate_raw)}% KSI gốc  ·  {num(100*summary.ksi_rate_adj)}% KSI điều chỉnh",
             "Vụ tử vong nhận 1. Các vụ khác dùng xác suất xếp mức nghiêm trọng do DfT cung cấp.")])
    s=slide("Giới hạn 20 và 30 mph","RQ1 · Đặc điểm đường")
    body(s,[(f"{num(a.value)} điểm phần trăm","Chênh lệch tỷ lệ KSI dự đoán giữa mức 20 và 30 mph. KTC 95% từ "+interval(a)+"."),
            (f"{num(a.n,0)} vụ đủ dữ liệu","Xét đồng thời hạng đường, giao lộ, khu vực, địa bàn và thời gian."),
            ("Mối liên hệ sau chuẩn hóa","Kết quả áp dụng cho những vụ tai nạn được ghi nhận.")])
    s=slide("Chiếu sáng khi trời tối","RQ2 · Điều kiện môi trường")
    body(s,[(f"{num(b.value)} điểm phần trăm",f"Đèn sáng so với không có đèn trong {num(b.n,0)} vụ đủ dữ liệu."),
            (f"{num(bs.value)} điểm phần trăm","Khi giới hạn ở nhóm có đủ vụ ở cả hai điều kiện. KTC 95% từ "+interval(bs)+"."),
            ("Độ nhạy theo khu vực","Hướng chênh lệch âm ổn định hơn ở nông thôn.")])
    s=slide("XGBoost và các biến đóng góp nhiều nhất","RQ3 · Dự đoán")
    picture(s,SHAP,.65,2.0,7.3,4.55)
    text(s,f"AP {num(m.adjusted_ap,3)}\n101.525 vụ kiểm tra năm 2025",8.08,2.18,4.5,1.1,23,True)
    text(s,"Số phương tiện, xe máy và xe đạp đứng đầu theo SHAP.\n\nKSI dự đoán bình quân thấp hơn mức quan sát.",8.08,3.55,4.5,2.65,20)
    s=slide("Chính sách 20 mph tại Wales","RQ4 · Thiết kế đánh giá")
    picture(s,DAG,.72,2.0,11.9,4.12)
    text(s,"DAG biểu diễn các quan hệ giả định. England là đối chứng trong phép sai biệt kép.",.72,6.22,11.9,.48,17)
    s=slide("Ước lượng và độ nhạy theo thời kỳ","RQ4 · Kết quả")
    picture(s,EVENT,.65,2.0,7.65,4.55)
    text(s,f"{num(w.did)} vụ/tháng",8.47,2.35,4.15,.62,28,True)
    text(s,f"KTC 95% xấp xỉ từ {interval(w,'low','high')}.\n\nChưa đủ bằng chứng kết luận chính sách làm giảm số vụ KSI.",8.47,3.23,4.15,2.67,21)
    s=slide("Kết quả nghiên cứu và demo","Kết luận")
    body(s,[("RQ1–RQ2","So sánh mối liên hệ giữa đặc điểm đường, chiếu sáng và KSI."),
            ("RQ3–RQ4","Giải thích dự đoán bằng SHAP. Ước lượng chính sách tại Wales còn bất định."),
            ("Demo Streamlit","Tổng quan → Wales → Kết quả nghiên cứu → RQ4.")])
    prs.save(OUT/"trinh_bay_cuoi_ky.pptx")


if __name__ == "__main__":
    main()
