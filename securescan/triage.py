"""Normalize alert metadata and calculate an explainable review priority."""
from hashlib import sha256

MAX_ISSUES = 1000
MAX_BYTES = 2 * 1024 * 1024
BASE = {"BLOCKER": 90, "CRITICAL": 75, "MAJOR": 55, "MINOR": 25, "INFO": 10}
IMPACT_MAP = {"BLOCKER": "BLOCKER", "HIGH": "CRITICAL", "MEDIUM": "MAJOR", "LOW": "MINOR", "INFO": "INFO"}
KINDS = {"VULNERABILITY", "SECURITY_HOTSPOT", "BUG", "CODE_SMELL", "UNKNOWN"}


def field(value, limit=300):
    return value.strip()[:limit] if isinstance(value, str) else ""


def severity_of(issue):
    value = field(issue.get("severity"), 30).upper()
    if value in BASE:
        return value
    if value in IMPACT_MAP:
        return IMPACT_MAP[value]
    impacts = issue.get("impacts")
    if isinstance(impacts, list):
        mapped = [
            IMPACT_MAP.get(field(x.get("severity"), 30).upper())
            for x in impacts if isinstance(x, dict)
            and field(x.get("softwareQuality"), 30).upper() == "SECURITY"
        ]
        known = [x for x in mapped if x]
        if known:
            return max(known, key=BASE.get)
    return "UNKNOWN"


def priority(severity, kind):
    """A workflow ordering heuristic, not an exploitability or risk assessment."""
    if severity == "UNKNOWN":
        return {"score": None, "label": "A classificar", "basis": "Severidade não reconhecida; revisar manualmente."}
    bonus = 10 if kind == "VULNERABILITY" else 5 if kind == "SECURITY_HOTSPOT" else 0
    score = min(100, BASE[severity] + bonus)
    label = "Urgente" if score >= 85 else "Alta" if score >= 65 else "Média" if score >= 35 else "Baixa"
    return {"score": score, "label": label, "basis": f"Severidade {severity} ({BASE[severity]}) + tipo ({bonus}), limitado a 100."}


def normalize_issue(issue):
    if not isinstance(issue, dict):
        raise ValueError("Cada alerta deve ser um objeto JSON.")
    key = field(issue.get("key"), 200)
    if not key:
        raise ValueError("Cada alerta precisa de uma chave 'key' não vazia.")
    component = field(issue.get("component"), 500)
    project = field(issue.get("project"), 200) or (component.split(":", 1)[0] if ":" in component else "Não especificado")
    kind = field(issue.get("type"), 40).upper()
    kind = kind if kind in KINDS else "UNKNOWN"
    severity = severity_of(issue)
    line = issue.get("line")
    line = line if type(line) is int and line > 0 else None
    uid = sha256(f"{project}\0{key}".encode()).hexdigest()[:24]
    return {
        "id": uid, "key": key, "project": project, "component": component or "Não informado",
        "line": line, "rule": field(issue.get("rule"), 140) or "Não informada",
        "message": field(issue.get("message"), 600) or "Sem descrição",
        "severity": severity, "kind": kind,
        "source_status": field(issue.get("issueStatus") or issue.get("status"), 50) or "Não informado",
        "priority": priority(severity, kind),
    }


def normalize(payload):
    rows = payload.get("issues") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise ValueError("Informe uma lista de alertas ou um objeto com a lista 'issues'.")
    if len(rows) > MAX_ISSUES:
        raise ValueError(f"Limite de {MAX_ISSUES} alertas por importação.")
    unique = {}
    for i, row in enumerate(rows, 1):
        try:
            item = normalize_issue(row)
        except ValueError as exc:
            raise ValueError(f"Alerta {i}: {exc}") from exc
        unique[item["id"]] = item
    return {"issues": list(unique.values()), "received": len(rows), "duplicates": len(rows) - len(unique)}
