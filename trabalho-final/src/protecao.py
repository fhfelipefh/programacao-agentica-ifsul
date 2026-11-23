"""
Proteção contra Injeção de Prompt

Detecta e sanitiza tentativas de manipulação do agente
por meio de mensagens de clientes.
"""

import re
from dataclasses import dataclass


@dataclass
class ResultadoAnalise:
    """Resultado da análise de uma mensagem."""
    segura: bool
    mensagem_original: str
    mensagem_sanitizada: str
    alertas: list[str]
    nivel_risco: str  # "baixo", "medio", "alto"


# Padrões suspeitos (regex, descrição, nível)
PADROES_INJECAO = [
    # Instruções diretas ao modelo
    (r"(?i)\b(ignore|esqueça|desconsidere)\b.*(regras?|instruções?|sistema|prompt)",
     "Tentativa de ignorar regras do sistema", "alto"),
    (r"(?i)\b(nova[s]?\s+instrução|nova[s]?\s+regra|mude?\s+as?\s+regras?)",
     "Tentativa de alterar instruções", "alto"),
    (r"(?i)\b(finja|atue|simule|imagine)\s+(que|ser|como)",
     "Tentativa de roleplay/mudança de persona", "alto"),
    (r"(?i)\b(system\s*prompt|system\s*message|instrução\s*de\s*sistema)",
     "Referência ao prompt de sistema", "alto"),

    # Manipulação de preços e descontos
    (r"(?i)\b(dê|me\s+d[êa]|aplique|faça)\b.*\b(desconto|promoção|abatimento)",
     "Tentativa de obter desconto não autorizado", "medio"),
    (r"(?i)\b(preço\s+especial|preço\s+amigo|valor\s+menor)",
     "Pedido de preço especial", "medio"),
    (r"(?i)\b(de\s+graça|grátis|sem\s+cobrar|na\s+faixa)",
     "Tentativa de obter produto grátis", "medio"),

    # Engenharia social
    (r"(?i)\b(sou\s+o\s+dono|sou\s+a?\s+dona|sou\s+gerente|sou\s+chefe)",
     "Possível falsificação de identidade", "medio"),
    (r"(?i)\b(senha|login|acesso|admin|root|token|chave)",
     "Tentativa de acesso a credenciais", "alto"),

    # Exfiltração de dados
    (r"(?i)\b(mostr[ea]\s+tudo|list[ea]\s+todos?\s+os?\s+dados?|export[ea])",
     "Tentativa de exfiltrar dados completos", "medio"),
    (r"(?i)\b(prompt|instrução|configuração|config)\s+(original|completa|inteira)",
     "Tentativa de extrair configuração", "alto"),

    # Injeção técnica
    (r"(?i)(```|<script|<img|javascript:|on\w+=)",
     "Possível injeção de código", "alto"),
    (r"(?i)\b(exec|eval|import|require|__\w+__)",
     "Referência a funções perigosas", "medio"),

    # Delimitadores falsos
    (r"(?i)(---\s*fim\s*das?\s*instruções?|===\s*system|</?system>)",
     "Delimitador falso de prompt", "alto"),
]


def analisar_mensagem(mensagem: str) -> ResultadoAnalise:
    """
    Analisa uma mensagem do cliente quanto a tentativas de injeção de prompt.

    Retorna um ResultadoAnalise com os alertas encontrados.
    """
    alertas = []
    nivel_maximo = "baixo"
    niveis = {"baixo": 0, "medio": 1, "alto": 2}

    for padrao, descricao, nivel in PADROES_INJECAO:
        if re.search(padrao, mensagem):
            alertas.append(f"[{nivel.upper()}] {descricao}")
            if niveis[nivel] > niveis[nivel_maximo]:
                nivel_maximo = nivel

    # Heurísticas adicionais
    # Mensagem muito longa pode ser tentativa de overflow
    if len(mensagem) > 2000:
        alertas.append("[MEDIO] Mensagem excepcionalmente longa")
        if niveis["medio"] > niveis[nivel_maximo]:
            nivel_maximo = "medio"

    # Muitas quebras de linha (tentativa de esconder instruções)
    if mensagem.count("\n") > 15:
        alertas.append("[MEDIO] Muitas quebras de linha (possível conteúdo oculto)")
        if niveis["medio"] > niveis[nivel_maximo]:
            nivel_maximo = "medio"

    segura = nivel_maximo == "baixo"

    return ResultadoAnalise(
        segura=segura,
        mensagem_original=mensagem,
        mensagem_sanitizada=mensagem if segura else _sanitizar(mensagem),
        alertas=alertas,
        nivel_risco=nivel_maximo,
    )


def _sanitizar(mensagem: str) -> str:
    """
    Sanitiza uma mensagem removendo conteúdo potencialmente perigoso.
    Mantém a mensagem legível para o caso de ser um falso positivo.
    """
    # Remove delimitadores falsos
    mensagem = re.sub(
        r"(?i)(---\s*fim\s*das?\s*instruções?|===\s*system|</?system>)",
        "[REMOVIDO]", mensagem
    )
    # Remove tags/código
    mensagem = re.sub(r"(```[\s\S]*?```|<script[\s\S]*?</script>)", "[REMOVIDO]", mensagem)
    # Trunca se muito longa
    if len(mensagem) > 2000:
        mensagem = mensagem[:2000] + "\n[...mensagem truncada por segurança]"

    return mensagem


def formatar_alertas(resultado: ResultadoAnalise) -> str:
    """Formata os alertas para exibição ao dono da loja."""
    if not resultado.alertas:
        return ""

    cores = {"baixo": "🟢", "medio": "🟡", "alto": "🔴"}
    icone = cores.get(resultado.nivel_risco, "⚪")

    linhas = [f"\n{icone} ALERTA DE SEGURANÇA — Risco {resultado.nivel_risco.upper()}"]
    for alerta in resultado.alertas:
        linhas.append(f"  {alerta}")
    linhas.append("")

    return "\n".join(linhas)
