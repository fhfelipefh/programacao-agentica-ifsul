"""
Skills (Ferramentas) do Agente Atendente

Funções que o agente pode chamar para consultar o estoque,
verificar preços e montar orçamentos.
"""

import csv
import os
from difflib import SequenceMatcher
from typing import Optional

from config import CAMINHO_ESTOQUE


def _carregar_estoque() -> list[dict]:
    """Carrega o CSV de estoque e retorna lista de dicionários."""
    caminho = os.path.normpath(CAMINHO_ESTOQUE)
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _similaridade(a: str, b: str) -> float:
    """Calcula similaridade entre duas strings (0 a 1)."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _buscar_produtos(termo: str) -> list[dict]:
    """Busca produtos por nome, código ou categoria (busca fuzzy)."""
    estoque = _carregar_estoque()
    termo_lower = termo.lower().strip()
    resultados = []

    for item in estoque:
        # Busca exata por código
        if item["codigo"].lower() == termo_lower:
            resultados.append((1.0, item))
            continue

        # Busca por nome (fuzzy)
        nome = item["produto"].lower()
        if termo_lower in nome:
            resultados.append((0.9, item))
        elif _similaridade(termo_lower, nome) > 0.4:
            resultados.append((_similaridade(termo_lower, nome), item))
        # Busca por categoria
        elif termo_lower in item["categoria"].lower():
            resultados.append((0.5, item))

    resultados.sort(key=lambda x: x[0], reverse=True)
    return [r[1] for r in resultados[:10]]


# ============================================================
# FERRAMENTAS EXPOSTAS AO AGENTE
# ============================================================

def consultar_produto(nome_ou_codigo: str) -> str:
    """
    Busca um produto pelo nome, código ou categoria.
    Retorna informações sobre os produtos encontrados.
    """
    resultados = _buscar_produtos(nome_ou_codigo)
    if not resultados:
        return f"Nenhum produto encontrado para '{nome_ou_codigo}'."

    linhas = [f"Encontrei {len(resultados)} produto(s):\n"]
    for p in resultados:
        em_estoque = int(p["estoque"]) > 0
        status = f"{p['estoque']} em estoque" if em_estoque else "FORA DE ESTOQUE"
        linhas.append(
            f"- [{p['codigo']}] {p['produto']}\n"
            f"  Categoria: {p['categoria']} | "
            f"Preço: R$ {float(p['preco_unitario']):.2f}/{p['unidade']} | "
            f"Estoque: {status}\n"
            f"  {p['descricao']}"
        )
    return "\n".join(linhas)


def verificar_estoque(nome_ou_codigo: str) -> str:
    """
    Verifica a disponibilidade de um produto no estoque.
    Retorna quantidade disponível e se está abaixo do mínimo.
    """
    resultados = _buscar_produtos(nome_ou_codigo)
    if not resultados:
        return f"Produto '{nome_ou_codigo}' não encontrado no estoque."

    linhas = []
    for p in resultados[:5]:
        qtd = int(p["estoque"])
        minimo = int(p["estoque_minimo"])
        if qtd == 0:
            status = "❌ FORA DE ESTOQUE"
        elif qtd <= minimo:
            status = f"⚠️ ESTOQUE BAIXO ({qtd} restantes, mínimo: {minimo})"
        else:
            status = f"✅ Disponível ({qtd} em estoque)"
        linhas.append(f"- {p['produto']}: {status}")

    return "\n".join(linhas)


def consultar_preco(nome_ou_codigo: str) -> str:
    """
    Consulta o preço de um ou mais produtos.
    """
    resultados = _buscar_produtos(nome_ou_codigo)
    if not resultados:
        return f"Produto '{nome_ou_codigo}' não encontrado."

    linhas = []
    for p in resultados[:5]:
        linhas.append(
            f"- {p['produto']}: R$ {float(p['preco_unitario']):.2f} / {p['unidade']}"
        )
    return "\n".join(linhas)


def montar_orcamento(itens: list[dict]) -> str:
    """
    Monta um orçamento a partir de uma lista de itens.
    Cada item deve ter 'produto' (nome ou código) e 'quantidade'.

    Exemplo de entrada:
    [{"produto": "ureia", "quantidade": 10}, {"produto": "NPK", "quantidade": 5}]
    """
    estoque = _carregar_estoque()
    linhas_orcamento = []
    total = 0.0
    itens_nao_encontrados = []

    linhas_orcamento.append("=" * 55)
    linhas_orcamento.append("       ORÇAMENTO — AGROPECUÁRIA AGROVIDA")
    linhas_orcamento.append("=" * 55)

    for item in itens:
        termo = item.get("produto", "")
        qtd = item.get("quantidade", 1)
        if isinstance(qtd, str):
            try:
                qtd = int(qtd)
            except ValueError:
                qtd = 1

        encontrados = _buscar_produtos(termo)
        if not encontrados:
            itens_nao_encontrados.append(termo)
            continue

        p = encontrados[0]  # Pega o mais relevante
        preco = float(p["preco_unitario"])
        subtotal = preco * qtd
        total += subtotal

        disponivel = int(p["estoque"])
        aviso = ""
        if qtd > disponivel:
            aviso = f" ⚠️ (só temos {disponivel})"

        linhas_orcamento.append(
            f"\n{p['produto']}\n"
            f"  Cód: {p['codigo']} | {qtd} x R$ {preco:.2f}/{p['unidade']}\n"
            f"  Subtotal: R$ {subtotal:.2f}{aviso}"
        )

    linhas_orcamento.append("\n" + "-" * 55)
    linhas_orcamento.append(f"  TOTAL: R$ {total:.2f}")
    linhas_orcamento.append("-" * 55)

    if itens_nao_encontrados:
        linhas_orcamento.append(
            f"\n⚠️ Produtos não encontrados: {', '.join(itens_nao_encontrados)}"
        )

    linhas_orcamento.append(
        "\nOrçamento válido por 3 dias úteis. Sujeito à disponibilidade."
    )

    return "\n".join(linhas_orcamento)


def listar_categorias() -> str:
    """Lista todas as categorias de produtos disponíveis na loja."""
    estoque = _carregar_estoque()
    categorias: dict[str, int] = {}
    for p in estoque:
        cat = p["categoria"]
        categorias[cat] = categorias.get(cat, 0) + 1

    linhas = ["Categorias disponíveis:\n"]
    for cat, qtd in sorted(categorias.items()):
        linhas.append(f"- {cat} ({qtd} produtos)")
    return "\n".join(linhas)


# ============================================================
# DEFINIÇÕES DAS FERRAMENTAS PARA O LLM (OpenAI Function Calling)
# ============================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "consultar_produto",
            "description": "Busca um produto pelo nome, código ou categoria. Retorna informações completas: nome, código, preço, unidade, estoque e descrição.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome_ou_codigo": {
                        "type": "string",
                        "description": "Nome do produto, código ou categoria a buscar. Exemplos: 'ureia', '006', 'fertilizantes', 'semente de soja'."
                    }
                },
                "required": ["nome_ou_codigo"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "verificar_estoque",
            "description": "Verifica a disponibilidade de um produto no estoque. Informa quantidade e se está abaixo do mínimo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome_ou_codigo": {
                        "type": "string",
                        "description": "Nome do produto ou código para verificar estoque."
                    }
                },
                "required": ["nome_ou_codigo"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_preco",
            "description": "Consulta o preço de um produto. Retorna preço unitário e unidade de venda.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome_ou_codigo": {
                        "type": "string",
                        "description": "Nome do produto ou código para consultar preço."
                    }
                },
                "required": ["nome_ou_codigo"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "montar_orcamento",
            "description": "Monta um orçamento com vários produtos e quantidades. Calcula subtotais e total. Verifica disponibilidade de estoque.",
            "parameters": {
                "type": "object",
                "properties": {
                    "itens": {
                        "type": "array",
                        "description": "Lista de itens do orçamento.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "produto": {
                                    "type": "string",
                                    "description": "Nome ou código do produto."
                                },
                                "quantidade": {
                                    "type": "integer",
                                    "description": "Quantidade desejada."
                                }
                            },
                            "required": ["produto", "quantidade"]
                        }
                    }
                },
                "required": ["itens"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "listar_categorias",
            "description": "Lista todas as categorias de produtos disponíveis na loja com a quantidade de itens em cada uma.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
]

# Mapa de funções para execução
TOOL_FUNCTIONS = {
    "consultar_produto": consultar_produto,
    "verificar_estoque": verificar_estoque,
    "consultar_preco": consultar_preco,
    "montar_orcamento": montar_orcamento,
    "listar_categorias": listar_categorias,
}
