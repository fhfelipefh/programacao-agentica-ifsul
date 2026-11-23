"""
Interface CLI — Agente Atendente da Agropecuária AgroVida

Simula um fluxo de mensagens onde:
1. O cliente envia uma mensagem
2. O agente redige uma resposta
3. A dona da loja revisa e aprova (ou edita) antes de "enviar"

Funciona em modo DEMO (sem API key) ou modo API (com OpenRouter).
"""

import sys
import os
from datetime import datetime

# Adiciona o diretório src ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agente import AgenteAtendente
from protecao import formatar_alertas, analisar_mensagem
from config import MODO_DEMO


# ============================================================
# CORES PARA O TERMINAL
# ============================================================

class Cores:
    RESET = "\033[0m"
    VERDE = "\033[92m"
    AMARELO = "\033[93m"
    VERMELHO = "\033[91m"
    AZUL = "\033[94m"
    CIANO = "\033[96m"
    CINZA = "\033[90m"
    NEGRITO = "\033[1m"
    BRANCO = "\033[97m"


def cor(texto: str, cor_codigo: str) -> str:
    """Aplica cor ao texto."""
    return f"{cor_codigo}{texto}{Cores.RESET}"


# ============================================================
# INTERFACE
# ============================================================

def banner():
    """Exibe o banner inicial."""
    print()
    print(cor("=" * 60, Cores.VERDE))
    print(cor("  🌾  AGROPECUÁRIA AGROVIDA — Atendente Virtual", Cores.NEGRITO))
    print(cor("=" * 60, Cores.VERDE))

    if MODO_DEMO:
        print(cor("\n  ⚠️  MODO DEMONSTRAÇÃO (sem API key)", Cores.AMARELO))
        print(cor("  Configure OPENROUTER_API_KEY em .env para usar a API.\n", Cores.CINZA))
    else:
        print(cor("\n  ✅  Conectado à API", Cores.VERDE))
        print()

    print(cor("  Fluxo:", Cores.CIANO))
    print(cor("  1. Cliente envia mensagem", Cores.CINZA))
    print(cor("  2. Agente redige resposta (usando skills)", Cores.CINZA))
    print(cor("  3. Dona da loja revisa e aprova antes de enviar", Cores.CINZA))
    print()
    print(cor("  Comandos:", Cores.CIANO))
    print(cor("  /sair     — encerra o atendimento", Cores.CINZA))
    print(cor("  /limpar   — limpa o histórico da conversa", Cores.CINZA))
    print(cor("  /estoque  — mostra resumo do estoque", Cores.CINZA))
    print(cor("  /ajuda    — mostra esta mensagem", Cores.CINZA))
    print()
    print(cor("-" * 60, Cores.VERDE))
    print()


def exibir_mensagem_cliente(mensagem: str):
    """Exibe a mensagem do cliente formatada."""
    hora = datetime.now().strftime("%H:%M")
    print(f"\n{cor('📱 CLIENTE', Cores.AZUL)} {cor(f'[{hora}]', Cores.CINZA)}")
    print(cor(f"  {mensagem}", Cores.BRANCO))


def exibir_rascunho_agente(resposta: str, metadados: dict):
    """Exibe o rascunho da resposta do agente para revisão."""
    hora = datetime.now().strftime("%H:%M")

    # Alertas de segurança
    analise_seg = metadados.get("seguranca", {})
    if analise_seg.get("alertas"):
        nivel = analise_seg["nivel_risco"]
        icones = {"baixo": "🟢", "medio": "🟡", "alto": "🔴"}
        icone = icones.get(nivel, "⚪")
        print(f"\n{cor(f'{icone} ALERTA DE SEGURANÇA — Risco {nivel.upper()}', Cores.VERMELHO)}")
        for alerta in analise_seg["alertas"]:
            print(cor(f"  {alerta}", Cores.AMARELO))

    # Ferramentas usadas
    ferramentas = metadados.get("ferramentas_usadas", [])
    if ferramentas:
        nomes = [f["nome"] for f in ferramentas]
        print(f"\n{cor('🔧 Skills usadas:', Cores.CIANO)} {', '.join(nomes)}")

    # Rascunho
    print(f"\n{cor('📝 RASCUNHO DO AGENTE', Cores.AMARELO)} {cor(f'[{hora}]', Cores.CINZA)}")
    print(cor("  ┌" + "─" * 55 + "┐", Cores.AMARELO))
    for linha in resposta.split("\n"):
        print(cor("  │ ", Cores.AMARELO) + linha)
    print(cor("  └" + "─" * 55 + "┘", Cores.AMARELO))


def solicitar_aprovacao() -> tuple[str, str]:
    """
    Pede à dona da loja para aprovar, editar ou rejeitar o rascunho.

    Retorna: (acao, texto_editado_ou_vazio)
    """
    print(f"\n{cor('👩‍🌾 DONA DA LOJA — Revisão:', Cores.VERDE)}")
    print(cor("  [Enter] Aprovar e enviar", Cores.CINZA))
    print(cor("  [e]     Editar resposta", Cores.CINZA))
    print(cor("  [r]     Rejeitar (não enviar)", Cores.CINZA))

    try:
        escolha = input(cor("\n  Sua decisão: ", Cores.VERDE)).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return "sair", ""

    if escolha == "" or escolha == "s":
        return "aprovar", ""
    elif escolha == "e":
        print(cor("\n  Digite a resposta editada (Enter duas vezes para confirmar):", Cores.VERDE))
        linhas = []
        try:
            while True:
                linha = input(cor("  > ", Cores.VERDE))
                if linha == "" and linhas and linhas[-1] == "":
                    linhas.pop()  # Remove o Enter vazio extra
                    break
                linhas.append(linha)
        except (EOFError, KeyboardInterrupt):
            return "rejeitar", ""
        return "editar", "\n".join(linhas)
    elif escolha == "r":
        return "rejeitar", ""
    else:
        return "aprovar", ""


def exibir_mensagem_enviada(resposta: str):
    """Exibe a mensagem final enviada ao cliente."""
    hora = datetime.now().strftime("%H:%M")
    print(f"\n{cor('✅ ENVIADO AO CLIENTE', Cores.VERDE)} {cor(f'[{hora}]', Cores.CINZA)}")
    print(cor("  ┌" + "─" * 55 + "┐", Cores.VERDE))
    for linha in resposta.split("\n"):
        print(cor("  │ ", Cores.VERDE) + linha)
    print(cor("  └" + "─" * 55 + "┘", Cores.VERDE))


def comando_estoque():
    """Mostra um resumo rápido do estoque."""
    from skills import listar_categorias, _carregar_estoque

    print(f"\n{cor('📦 RESUMO DO ESTOQUE', Cores.CIANO)}")
    print(cor("-" * 40, Cores.CINZA))

    estoque = _carregar_estoque()
    total_itens = len(estoque)
    total_valor = sum(float(p["preco_unitario"]) * int(p["estoque"]) for p in estoque)
    fora_estoque = sum(1 for p in estoque if int(p["estoque"]) == 0)
    estoque_baixo = sum(
        1 for p in estoque
        if 0 < int(p["estoque"]) <= int(p["estoque_minimo"])
    )

    print(f"  Total de produtos: {total_itens}")
    print(f"  Valor total em estoque: R$ {total_valor:,.2f}")
    print(f"  Fora de estoque: {fora_estoque}")
    print(f"  Estoque baixo: {estoque_baixo}")
    print()
    print(listar_categorias())
    print()


def main():
    """Loop principal da interface."""
    banner()
    agente = AgenteAtendente()

    while True:
        try:
            mensagem = input(cor("💬 Mensagem do cliente (ou /ajuda): ", Cores.AZUL)).strip()
        except (EOFError, KeyboardInterrupt):
            print(cor("\n\n👋 Atendimento encerrado. Até logo!", Cores.VERDE))
            break

        if not mensagem:
            continue

        # Comandos
        if mensagem.startswith("/"):
            cmd = mensagem.lower()
            if cmd == "/sair":
                print(cor("\n👋 Atendimento encerrado. Até logo!", Cores.VERDE))
                break
            elif cmd == "/limpar":
                agente.limpar_historico()
                print(cor("\n🧹 Histórico limpo.\n", Cores.CIANO))
                continue
            elif cmd == "/estoque":
                comando_estoque()
                continue
            elif cmd == "/ajuda":
                banner()
                continue
            else:
                print(cor(f"\n  Comando '{cmd}' não reconhecido. Use /ajuda.\n", Cores.AMARELO))
                continue

        # 1. Exibe mensagem do cliente
        exibir_mensagem_cliente(mensagem)

        # 2. Agente processa e gera rascunho
        print(cor("\n  ⏳ Agente processando...", Cores.CINZA))
        resposta, metadados = agente.processar_mensagem(mensagem)

        # 3. Exibe rascunho para a dona da loja
        exibir_rascunho_agente(resposta, metadados)

        # 4. Solicita aprovação
        acao, texto_editado = solicitar_aprovacao()

        if acao == "aprovar":
            exibir_mensagem_enviada(resposta)
        elif acao == "editar":
            exibir_mensagem_enviada(texto_editado)
        elif acao == "rejeitar":
            print(cor("\n  ❌ Resposta rejeitada. Mensagem não enviada.\n", Cores.VERMELHO))
        elif acao == "sair":
            print(cor("\n👋 Atendimento encerrado. Até logo!", Cores.VERDE))
            break

        print()


if __name__ == "__main__":
    main()
