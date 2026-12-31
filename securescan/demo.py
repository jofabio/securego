"""Fictitious alert metadata; no real scan, paths or research records."""
from random import Random

PATTERNS = [
    ("py:demo-01", "Validação de entradas precisa de revisão", "VULNERABILITY", "CRITICAL", "api/validation.py"),
    ("py:demo-02", "Permissões de acesso devem ser verificadas", "SECURITY_HOTSPOT", "MAJOR", "api/access.py"),
    ("js:demo-03", "Revisar tratamento de conteúdo não confiável", "VULNERABILITY", "BLOCKER", "ui/components.js"),
    ("py:demo-04", "Política de registros deve evitar dados pessoais", "SECURITY_HOTSPOT", "MINOR", "core/logging.py"),
    ("py:demo-05", "Configuração de sessão precisa de revisão", "VULNERABILITY", "MAJOR", "core/session.py"),
    ("py:demo-06", "Tratamento de exceções incompleto", "BUG", "MAJOR", "core/errors.py"),
    ("js:demo-07", "Revisar complexidade e organização da função", "CODE_SMELL", "MINOR", "ui/helpers.js"),
    ("py:demo-08", "Dependência de configuração deve ser documentada", "CODE_SMELL", "INFO", "core/config.py"),
    ("py:demo-09", "Revisar controles de acesso a registros", "VULNERABILITY", "CRITICAL", "api/records.py"),
    ("js:demo-10", "Revisar política de conteúdo da página", "SECURITY_HOTSPOT", "UNKNOWN", "ui/policy.js"),
]
PROJECTS = ("portal-demo", "catalogo-demo", "servicos-demo")


def sample():
    rng = Random(2027)
    issues = []
    for i in range(48):
        rule, msg, kind, sev, path = rng.choice(PATTERNS)
        project = PROJECTS[i % len(PROJECTS)]
        issues.append({"key": f"DEMO-{i + 1:03d}", "project": project, "component": f"{project}:{path}",
                       "rule": rule, "message": msg, "type": kind, "severity": sev,
                       "line": rng.randint(12, 180), "status": "OPEN"})
    return {"issues": issues}
