import re
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from backend.parser import parse_medical_report


DIST_DIR = Path(__file__).parent / "dist"

app = Flask(__name__, static_folder=None)


doctors = [
    {
        "id": "D001",
        "name": "周医生",
        "phone": "13800002168",
        "hospital": "华东医学中心",
        "department": "呼吸与危重症医学科",
    }
]

patients = [
    {
        "id": "P20260608001",
        "name": "李明",
        "age": 48,
        "sex": "男",
        "lastVisit": "2026-06-08",
        "diagnosis": "肺部感染待排",
        "risk": "中风险",
        "records": [
            {"date": "2026-06-08", "title": "胸部CT报告", "note": "右肺下叶感染性病变可能，建议结合炎症指标复查。"},
            {"date": "2026-05-24", "title": "门诊随访", "note": "咳嗽较前减轻，继续观察体温和痰液变化。"},
            {"date": "2026-04-16", "title": "初次建档", "note": "完成基础病史、过敏史、用药史采集。"},
        ],
    },
    {
        "id": "P20260530007",
        "name": "王琴",
        "age": 61,
        "sex": "女",
        "lastVisit": "2026-05-30",
        "diagnosis": "冠心病术后随访",
        "risk": "高风险",
        "records": [
            {"date": "2026-05-30", "title": "心电图复查", "note": "ST-T改变，建议结合临床症状及用药调整。"},
            {"date": "2026-04-28", "title": "用药评估", "note": "记录抗血小板药物和降压药服用情况。"},
        ],
    },
    {
        "id": "P20260519012",
        "name": "陈宇",
        "age": 36,
        "sex": "男",
        "lastVisit": "2026-05-19",
        "diagnosis": "慢性胃炎",
        "risk": "低风险",
        "records": [
            {"date": "2026-05-19", "title": "胃镜报告", "note": "胃窦黏膜充血水肿，建议规范治疗及饮食调整。"},
            {"date": "2026-03-11", "title": "幽门螺杆菌检测", "note": "结果阳性，已记录根除治疗方案。"},
        ],
    },
]

dictionary = [
    {"plain": "喘不上气", "academic": "呼吸困难", "category": "症状", "scene": "呼吸系统问诊"},
    {"plain": "心口疼", "academic": "胸痛", "category": "症状", "scene": "急诊分诊、心内科"},
    {"plain": "烧得厉害", "academic": "高热", "category": "体征", "scene": "感染评估"},
    {"plain": "胃里反酸", "academic": "反酸", "category": "症状", "scene": "消化系统问诊"},
    {"plain": "腿肿", "academic": "下肢水肿", "category": "体征", "scene": "心肾功能评估"},
    {"plain": "脑袋发晕", "academic": "头晕", "category": "症状", "scene": "神经系统问诊"},
    {"plain": "咳黄痰", "academic": "咳黄色脓痰", "category": "症状", "scene": "呼吸道感染"},
    {"plain": "拉稀", "academic": "腹泻", "category": "症状", "scene": "消化系统问诊"},
    {"plain": "窜稀", "academic": "腹泻", "category": "症状", "scene": "消化系统问诊"},
    {"plain": "大便稀", "academic": "腹泻", "category": "症状", "scene": "消化系统问诊"},
    {"plain": "水样便", "academic": "水样腹泻", "category": "症状", "scene": "消化系统问诊"},
    {"plain": "脑袋疼", "academic": "头痛", "category": "症状", "scene": "神经系统问诊"},
]

reports = []

CLINICAL_TERM_MAP = {
    "发烧": "发热",
    "烧": "发热",
    "高烧": "高热",
    "低烧": "低热",
    "咳嗽": "咳嗽",
    "拉稀": "腹泻",
    "窜稀": "腹泻",
    "拉肚子": "腹泻",
    "肚子拉": "腹泻",
    "大便稀": "腹泻",
    "水样便": "水样腹泻",
    "跑厕所": "腹泻",
    "没劲": "乏力",
    "浑身乏力": "乏力",
    "浑身没劲": "乏力",
    "全身没劲": "乏力",
    "喘不上气": "呼吸困难",
    "胸口疼": "胸痛",
    "心口疼": "胸痛",
    "肚子疼": "腹痛",
    "想吐": "恶心",
    "吐": "呕吐",
    "嗓子疼": "咽痛",
    "头疼": "头痛",
    "脑袋疼": "头痛",
    "头痛": "头痛",
    "头晕": "头晕",
}

CLINICAL_SYMPTOMS = [
    "发热",
    "高热",
    "低热",
    "咳嗽",
    "咳痰",
    "乏力",
    "呼吸困难",
    "胸痛",
    "腹痛",
    "腹泻",
    "水样腹泻",
    "恶心",
    "呕吐",
    "咽痛",
    "头痛",
    "头晕",
]

DURATION_RE = re.compile(r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>小时|天|日|周|星期|月|年)")
RELATIVE_DAY_RE = re.compile(r"第\s*(?P<day>\d+|一|二|两|三|四|五|六|七|八|九|十)\s*天")
TEMPERATURE_RE = re.compile(r"(?P<temp>3[5-9](?:\.\d)?|4[0-2](?:\.\d)?)\s*(?:度|℃|摄氏度)?")
ALLERGY_RE = re.compile(
    r"(?:对|吃|服用|使用|打|注射|用了|用)(?P<drug>[\u4e00-\u9fa5A-Za-z0-9、，,和及以及]{1,40}?)"
    r"(?:过敏|不耐受|不能用|不敢用|会起疹|起皮疹|起红疹|起荨麻疹|会喘|会肿|用了会过敏)"
)
ALLERGY_PREFIX_RE = re.compile(r"(?:过敏药物|药物过敏史|过敏史)[:：为是]?(?P<drugs>[\u4e00-\u9fa5A-Za-z0-9、，,和及以及]+)")
KNOWN_ALLERGENS = [
    "青霉素",
    "阿莫西林",
    "头孢",
    "头孢菌素",
    "磺胺",
    "布洛芬",
    "阿司匹林",
    "双氯芬酸",
    "左氧氟沙星",
    "氧氟沙星",
    "红霉素",
    "罗红霉素",
    "阿奇霉素",
    "庆大霉素",
    "链霉素",
    "碘造影剂",
    "造影剂",
    "碘伏",
    "酒精",
]


def make_structured_fields(parsed: dict, report_type: str) -> list[dict]:
    extracted = parsed.get("extracted", {})
    symptoms = extracted.get("symptoms", [])
    indicators = extracted.get("indicators", [])
    diagnoses = extracted.get("diagnoses", [])

    symptom_text = "、".join(item.get("name", "") for item in symptoms if item.get("name")) or "未识别"
    indicator_text = "、".join(
        f"{item.get('name', '')} {item.get('value', '')}{item.get('unit', '')}"
        for item in indicators
        if item.get("name")
    ) or "未识别"
    diagnosis_text = "、".join(item.get("name", "") for item in diagnoses if item.get("name")) or "未识别"

    return [
        {"name": "主诉/症状", "value": symptom_text, "confidence": "92%", "status": "已识别"},
        {"name": "报告类型", "value": report_type or "未选择", "confidence": "99%", "status": "已确认"},
        {"name": "检查指标", "value": indicator_text, "confidence": "90%", "status": "待复核" if indicators else "未识别"},
        {"name": "诊断倾向", "value": diagnosis_text, "confidence": "88%", "status": "待复核" if diagnoses else "未识别"},
        {"name": "标准化文本", "value": parsed.get("preprocessing", {}).get("standardized", ""), "confidence": "94%", "status": "已生成"},
    ]


def dictionary_term_map() -> dict[str, str]:
    terms = {
        item["plain"]: item["academic"]
        for item in dictionary
        if item.get("plain") and item.get("academic") and item["plain"] != item["academic"]
    }
    terms.update(CLINICAL_TERM_MAP)
    terms = {plain: academic for plain, academic in terms.items() if plain != academic}
    return terms


def dictionary_symptom_terms() -> list[str]:
    terms = set(CLINICAL_SYMPTOMS)
    for item in dictionary:
        if item.get("category") in {"症状", "体征"} and item.get("academic"):
            terms.add(item["academic"])
    return sorted(terms, key=len, reverse=True)


def standardize_patient_speech(text: str) -> str:
    standardized = text.strip()
    for plain, academic in sorted(dictionary_term_map().items(), key=lambda item: len(item[0]), reverse=True):
        standardized = standardized.replace(plain, academic)
    return standardized


def parse_day_value(value: str) -> int | None:
    if value.isdigit():
        return int(value)
    mapping = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
    return mapping.get(value)


def duration_to_days(match: re.Match | None) -> int | None:
    if not match:
        return None
    try:
        value = float(match.group("value"))
    except ValueError:
        return None
    unit = match.group("unit")
    if unit in {"天", "日"}:
        return max(1, int(value))
    if unit in {"周", "星期"}:
        return max(1, int(value * 7))
    if unit == "月":
        return max(1, int(value * 30))
    if unit == "年":
        return max(1, int(value * 365))
    return None


def days_to_text(days: int | None) -> str:
    if not days or days < 1:
        return ""
    return f"{days}天"


def infer_total_course_days(text: str) -> int | None:
    durations = [duration_to_days(match) for match in DURATION_RE.finditer(text)]
    durations = [value for value in durations if value]
    return max(durations) if durations else None


def infer_symptom_duration(text: str, index: int, total_course_days: int | None) -> str:
    forward_window = text[index : min(len(text), index + 24)]
    forward_segment = re.split(r"[，。；;、]", forward_window)[0]
    local_match = DURATION_RE.search(forward_segment)
    if local_match:
        return local_match.group(0)

    prior_window = text[max(0, index - 30) : index]
    if any(word in prior_window for word in ["今天开始", "今日开始", "当天开始", "今天出现", "今日出现"]):
        return "1天"

    relative_matches = list(RELATIVE_DAY_RE.finditer(prior_window))
    if relative_matches and total_course_days:
        start_day = parse_day_value(relative_matches[-1].group("day"))
        if start_day:
            return days_to_text(total_course_days - start_day + 1)

    return ""


def extract_clinical_symptoms(text: str) -> list[dict]:
    symptoms = []
    total_course_days = infer_total_course_days(text)
    for symptom in dictionary_symptom_terms():
        index = text.find(symptom)
        if index == -1:
            continue
        window = text[max(0, index - 12) : min(len(text), index + 24)]
        forward_window = text[index : min(len(text), index + 24)]
        temp_match = TEMPERATURE_RE.search(forward_window) or TEMPERATURE_RE.search(window)
        duration = infer_symptom_duration(text, index, total_course_days)
        severity = ""
        if symptom in {"发热", "高热", "低热"} and temp_match:
            temp = float(temp_match.group("temp"))
            if temp >= 39:
                severity = "高热"
            elif temp >= 38:
                severity = "中度发热"
            else:
                severity = "低热"
        elif any(word in window for word in ["明显", "严重", "一直", "加重"]):
            severity = "明显"
        elif any(word in window for word in ["轻微", "有点"]):
            severity = "轻微"

        symptoms.append(
            {
                "index": index,
                "name": "发热" if symptom in {"高热", "低热"} else symptom,
                "duration": duration,
                "severity": severity,
                "source": window,
            }
        )
    return sorted(symptoms, key=lambda item: item["index"])


def extract_allergies(text: str) -> list[str]:
    allergies = []

    def add_drug(raw: str) -> None:
        pieces = re.split(r"[、，,和及以及\s]+", raw)
        for piece in pieces:
            drug = piece.strip("，。；;、:： ")
            if not drug:
                continue
            if "对" in drug:
                drug = drug.split("对")[-1]
            for prefix in ["对", "吃", "服用", "使用", "注射", "打", "用了"]:
                if drug.startswith(prefix):
                    drug = drug[len(prefix) :]
            drug = drug.strip("，。；;、:： ")
            if drug and drug not in allergies:
                allergies.append(drug)

    for match in ALLERGY_PREFIX_RE.finditer(text):
        add_drug(match.group("drugs"))

    for match in ALLERGY_RE.finditer(text):
        add_drug(match.group("drug"))

    for allergen in KNOWN_ALLERGENS:
        if allergen in text and any(trigger in text for trigger in ["过敏", "不能用", "不耐受", "起疹", "红疹", "荨麻疹", "会喘", "会肿"]):
            add_drug(allergen)

    if any(word in text for word in ["无药物过敏", "没有药物过敏", "无过敏史", "不过敏"]):
        return ["未诉明确药物过敏史"]
    return allergies


def build_clinical_note(narration: str, diagnosis: str = "") -> dict:
    standardized = standardize_patient_speech(narration)
    symptoms = extract_clinical_symptoms(standardized)
    allergies = extract_allergies(standardized)

    first_symptom = symptoms[0] if symptoms else None
    chief_complaint = ""
    if first_symptom:
        chief_complaint = first_symptom["name"]
        if first_symptom["duration"]:
            chief_complaint += first_symptom["duration"]

    history_parts = []
    for symptom in symptoms:
        part = symptom["name"]
        details = []
        if symptom["duration"]:
            details.append(symptom["duration"])
        if symptom["severity"]:
            details.append(symptom["severity"])
        if details:
            part += f"（{'，'.join(details)}）"
        history_parts.append(part)

    allergy_text = "；药物过敏史：" + ("、".join(allergies) if allergies else "未提及")
    present_illness = "，".join(history_parts) + allergy_text if history_parts else allergy_text.lstrip("；")

    return {
        "patientNarration": narration,
        "standardizedNarration": standardized,
        "chiefComplaint": chief_complaint or "待医生补充",
        "presentIllness": present_illness,
        "diagnosis": diagnosis,
        "symptoms": symptoms,
        "allergies": allergies,
    }


@app.get("/")
def index():
    if (DIST_DIR / "index.html").exists():
        return send_from_directory(DIST_DIR, "index.html")
    return jsonify({"message": "后端 API 已启动", "api": "/api/bootstrap"})


@app.get("/api/bootstrap")
def bootstrap():
    return jsonify(
        {
            "doctor": doctors[0],
            "stats": {
                "todayReports": len(reports) + 128,
                "reviewFields": 17,
                "dictionaryTerms": len(dictionary),
                "patients": len(patients),
            },
            "patients": patients,
            "dictionary": dictionary,
        }
    )


@app.post("/api/doctors/login")
def doctor_login():
    payload = request.get_json(silent=True) or {}
    phone = str(payload.get("phone", "")).strip()
    doctor = next((item for item in doctors if item["phone"] == phone), doctors[0])
    return jsonify({"message": "登录成功", "doctor": doctor})


@app.post("/api/doctors/register")
def doctor_register():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    if not name or not phone:
        return jsonify({"error": "医生姓名和手机号不能为空"}), 400

    doctor = {
        "id": f"D{len(doctors) + 1:03d}",
        "name": name,
        "phone": phone,
        "hospital": str(payload.get("hospital", "")).strip() or "未填写",
        "department": str(payload.get("department", "")).strip() or "未填写",
    }
    doctors.append(doctor)
    return jsonify({"message": "注册成功", "doctor": doctor}), 201


@app.post("/api/parse")
def parse_report():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "请输入需要解析的医学文本"}), 400

    return jsonify(parse_medical_report(text))


@app.post("/api/reports/structure")
def structure_report():
    payload = request.get_json(silent=True) or {}
    clinical_text = "\n".join(
        str(payload.get(key, "")).strip()
        for key in ["patientNarration", "chiefComplaint", "presentIllness", "diagnosis"]
        if str(payload.get(key, "")).strip()
    )
    text = str(payload.get("reportText") or payload.get("text") or clinical_text).strip()
    if not text:
        return jsonify({"error": "原始报告文本不能为空"}), 400

    parsed = parse_medical_report(text)
    report = {
        "id": f"R{len(reports) + 1:05d}",
        "patientId": str(payload.get("patientId", "")).strip() or "未知患者",
        "patientName": str(payload.get("patientName", "")).strip() or "未填写",
        "reportType": str(payload.get("reportType", "")).strip() or "未选择",
        "rawText": text,
        "parsed": parsed,
        "structuredFields": make_structured_fields(parsed, str(payload.get("reportType", ""))),
    }
    reports.append(report)
    return jsonify(report), 201


@app.post("/api/reports/clinical-note")
def clinical_note():
    payload = request.get_json(silent=True) or {}
    narration = str(payload.get("patientNarration") or payload.get("text") or "").strip()
    diagnosis = str(payload.get("diagnosis", "")).strip()
    if not narration:
        return jsonify({"error": "病人口述内容不能为空"}), 400

    note = build_clinical_note(narration, diagnosis)
    note["id"] = f"CN{len(reports) + 1:05d}"
    return jsonify(note)


@app.get("/api/patients")
def list_patients():
    return jsonify({"patients": patients})


@app.get("/api/dictionary")
def list_dictionary():
    keyword = request.args.get("q", "").strip()
    items = dictionary
    if keyword:
        items = [
            item
            for item in dictionary
            if any(keyword in str(value) for value in item.values())
        ]
    return jsonify({"dictionary": items})


@app.post("/api/dictionary")
def add_dictionary_item():
    payload = request.get_json(silent=True) or {}
    plain = str(payload.get("plain", "")).strip()
    academic = str(payload.get("academic", "")).strip()
    if not plain or not academic:
        return jsonify({"error": "病人表达和学术词汇不能为空"}), 400

    item = {
        "plain": plain,
        "academic": academic,
        "category": str(payload.get("category", "")).strip() or "未分类",
        "scene": str(payload.get("scene", "")).strip() or "通用",
    }
    dictionary.append(item)
    return jsonify(item), 201


@app.get("/<path:path>")
def static_dist(path):
    target = DIST_DIR / path
    if target.exists():
        return send_from_directory(DIST_DIR, path)
    return send_from_directory(DIST_DIR, "index.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
