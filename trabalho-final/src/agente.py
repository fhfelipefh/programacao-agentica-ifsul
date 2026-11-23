"""
Agente Atendente — Agropecuária AgroVida

Agente que usa LLM com function calling para responder
perguntas de clientes sobre produtos, preços e orçamentos.
A dona da loja aprova cada resposta antes do envio.
"""

import json
import sys
from openai import OpenAI

from config import API_KEY, API_BASE_URL, MODEL_NAME, SYSTEM_PROMPT, MODO_DEMO
from skills import TOOL_DEFINITIONS, TOOL_FUNCTIONS
from protecao import analisar_mensagem


class AgenteAtendente:
    """Agente atendente com LLM e function calling."""

    def __init__(self):
        if not MODO_DEMO:
            self.client = OpenAI(
                api_key=API_KEY,
                base_url=API_BASE_URL,
            )
        else:
            self.client = None

        self.historico: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        # Remove definições duplicadas de ferramentas
        nomes_vistos = set()
        tools_unicos = []
        for t in TOOL_DEFINITIONS:
            nome = t["function"]["name"]
            if nome not in nomes_vistos:
                nomes_vistos.add(nome)
                tools_unicos.append(t)
        self.tools = tools_unicos

    def processar_mensagem(self, mensagem_cliente: str) -> tuple[str, dict]:
        """
        Processa uma mensagem do cliente e gera uma resposta.

        Retorna:
            (resposta_texto, metadados)
            metadados inclui: ferramentas usadas, alertas de segurança, etc.
        """
        # 1. Análise de segurança
        analise = analisar_mensagem(mensagem_cliente)
        metadados = {
            "seguranca": {
                "segura": analise.segura,
                "nivel_risco": analise.nivel_risco,
                "alertas": analise.alertas,
            },
            "ferramentas_usadas": [],
            "modo": "demo" if MODO_DEMO else "api",
        }

        # Usa mensagem sanitizada se necessário
        msg_para_agente = analise.mensagem_sanitizada

        if MODO_DEMO:
            return self._resposta_demo(msg_para_agente, metadados), metadados

        # 2. Adiciona mensagem ao histórico
        self.historico.append({"role": "user", "content": msg_para_agente})

        # 3. Loop de chamadas ao LLM (pode haver múltiplas tool calls)
        max_iteracoes = 5
        for _ in range(max_iteracoes):
            try:
                resposta = self.client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=self.historico,
                    tools=self.tools,
                    tool_choice="auto",
                )
            except Exception as e:
                return f"Erro ao consultar o modelo: {e}", metadados

            escolha = resposta.choices[0]

            # Se o modelo terminou (sem tool calls), retorna a resposta
            if escolha.finish_reason == "stop" or not escolha.message.tool_calls:
                texto_resposta = escolha.message.content or ""
                self.historico.append({"role": "assistant", "content": texto_resposta})
                return texto_resposta, metadados

            # 4. Executar tool calls
            msg_assistente = escolha.message
            self.historico.append({
                "role": "assistant",
                "content": msg_assistente.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        }
                    }
                    for tc in msg_assistente.tool_calls
                ]
            })

            for tool_call in msg_assistente.tool_calls:
                nome_funcao = tool_call.function.name
                try:
                    args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                metadados["ferramentas_usadas"].append({
                    "nome": nome_funcao,
                    "args": args,
                })

                # Executar a função
                funcao = TOOL_FUNCTIONS.get(nome_funcao)
                if funcao:
                    try:
                        resultado = funcao(**args)
                    except Exception as e:
                        resultado = f"Erro ao executar {nome_funcao}: {e}"
                else:
                    resultado = f"Ferramenta '{nome_funcao}' não encontrada."

                self.historico.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": resultado,
                })

        return "Desculpe, não consegui processar sua solicitação. Tente novamente.", metadados

    def _resposta_demo(self, mensagem: str, metadados: dict) -> str:
        """Gera uma resposta demonstrativa sem usar a API."""
        from skills import consultar_produto, montar_orcamento, listar_categorias

        msg_lower = mensagem.lower()

        # Detecta intenção básica
        if any(p in msg_lower for p in ["orçamento", "orcamento", "lista", "quero comprar"]):
            metadados["ferramentas_usadas"].append({"nome": "montar_orcamento", "args": {}})
            # Tenta extrair produtos da mensagem
            itens_exemplo = []
            palavras_chave = {
                "ureia": ("ureia", 1), "adubo": ("NPK", 1), "npk": ("NPK", 1),
                "soja": ("soja", 1), "milho": ("milho", 1), "arame": ("arame", 1),
                "ração": ("ração boi", 1), "racao": ("ração boi", 1),
                "semente": ("soja", 1), "glifosato": ("glifosato", 1),
                "sal": ("sal mineral", 1), "calcário": ("calcário", 1),
            }
            for palavra, (produto, qtd) in palavras_chave.items():
                if palavra in msg_lower:
                    itens_exemplo.append({"produto": produto, "quantidade": qtd})

            if itens_exemplo:
                orcamento = montar_orcamento(itens_exemplo)
                return (
                    f"Bom dia! Preparei o orçamento conforme solicitado:\n\n"
                    f"{orcamento}\n\n"
                    f"Posso ajudar com mais alguma coisa?"
                )

        if any(p in msg_lower for p in ["preço", "preco", "quanto", "valor", "custa"]):
            # Tenta encontrar o produto mencionado
            for palavra in msg_lower.split():
                if len(palavra) > 3:
                    resultado = consultar_produto(palavra)
                    if "Nenhum" not in resultado:
                        metadados["ferramentas_usadas"].append(
                            {"nome": "consultar_preco", "args": {"nome_ou_codigo": palavra}}
                        )
                        return f"Bom dia! Aqui estão as informações:\n\n{resultado}\n\nPosso ajudar com mais alguma coisa?"

        if any(p in msg_lower for p in ["tem", "estoque", "disponível", "disponivel"]):
            for palavra in msg_lower.split():
                if len(palavra) > 3:
                    resultado = consultar_produto(palavra)
                    if "Nenhum" not in resultado:
                        metadados["ferramentas_usadas"].append(
                            {"nome": "verificar_estoque", "args": {"nome_ou_codigo": palavra}}
                        )
                        return f"Bom dia! Verifiquei o estoque:\n\n{resultado}\n\nPosso ajudar com mais alguma coisa?"

        if any(p in msg_lower for p in ["categoria", "o que vocês", "o que vende", "produtos"]):
            metadados["ferramentas_usadas"].append({"nome": "listar_categorias", "args": {}})
            cats = listar_categorias()
            return f"Bom dia! Trabalhamos com várias linhas de produtos:\n\n{cats}\n\nPosso ajudar com mais alguma coisa?"

        if any(p in msg_lower for p in ["olá", "ola", "oi", "bom dia", "boa tarde", "boa noite"]):
            return (
                "Bom dia! Bem-vindo(a) à Agropecuária AgroVida! 🌾\n\n"
                "Posso ajudar com:\n"
                "• Consulta de produtos e preços\n"
                "• Verificação de estoque\n"
                "• Orçamentos\n\n"
                "O que o senhor(a) precisa?"
            )

        return (
            "Bom dia! Sou o atendente virtual da Agropecuária AgroVida.\n"
            "Posso ajudar com consultas de produtos, preços e orçamentos.\n"
            "Como posso ajudá-lo(a)?"
        )

    def limpar_historico(self):
        """Limpa o histórico mantendo apenas o prompt de sistema."""
        self.historico = [self.historico[0]]
