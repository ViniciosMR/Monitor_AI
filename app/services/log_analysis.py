import json

import httpx

from app.config import LLM_API_KEY, LLM_API_URL, LLM_MODEL


SIGNALS = (
    (("out of memory", "oom", "memoryerror"), "Possível esgotamento de memória."),
    (("timed out", "timeout", "deadline exceeded"), "Possível timeout ou serviço lento."),
    (("connection refused", "connection reset", "could not connect"), "Falha de conectividade entre serviços."),
    (("no space left", "disk full"), "Possível falta de espaço em disco."),
    (("permission denied", "access denied"), "Possível configuração incorreta de permissões."),
    (("traceback", "exception", "fatal", "error"), "O log contém erros que precisam ser investigados."),
)


def analyze_logs(log_text):
    normalized = log_text.lower()
    matching_lines = [
        line.strip()
        for line in log_text.splitlines()
        if any(signal in line.lower() for group, _ in SIGNALS for signal in group)
    ]
    causes = [
        description
        for group, description in SIGNALS
        if any(signal in normalized for signal in group)
    ]
    recommendations = [
        "Correlacione os horários dos erros com métricas e alterações recentes."
    ]
    if "memória" in " ".join(causes).lower():
        recommendations.append("Verifique consumo por processo, limites de memória e possíveis vazamentos.")
    if "timeout" in " ".join(causes).lower() or "lento" in " ".join(causes).lower():
        recommendations.append("Verifique latência, saturação e dependências chamadas pelo serviço.")
    if not causes:
        causes = ["Nenhum padrão de erro conhecido foi identificado automaticamente."]

    result = {
        "source": "rules",
        "summary": f"Foram analisadas {len(log_text.splitlines())} linhas; {len(matching_lines)} correspondem a sinais conhecidos.",
        "likely_causes": causes,
        "recommendations": recommendations,
        "anomalous_lines": matching_lines[:50],
        "llm_suggestion": None,
    }

    if LLM_API_KEY:
        result["llm_suggestion"] = _request_llm(log_text)
        result["source"] = "llm"

    return result


def _request_llm(log_text):
    response = httpx.post(
        LLM_API_URL,
        headers={"Authorization": f"Bearer {LLM_API_KEY}"},
        json={
            "model": LLM_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Analise logs de infraestrutura. Responda em português com "
                        "causas prováveis e ações práticas; não afirme certeza sem evidências."
                    ),
                },
                {"role": "user", "content": log_text},
            ],
            "temperature": 0.2,
        },
        timeout=20,
    )
    response.raise_for_status()
    try:
        suggestion = response.json()["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("The LLM provider returned an invalid response") from exc
    if not isinstance(suggestion, str) or not suggestion.strip():
        raise RuntimeError("The LLM provider returned an empty suggestion")
    return suggestion.strip()
