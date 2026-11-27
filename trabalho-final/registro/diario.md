# Registro de Desenvolvimento — Agente Atendente AgroVida

## Informações gerais

- **Aluno:** Felipe Moraes (felipemoraes.pf181@academico.ifsul.edu.br)
- **Harness de desenvolvimento:** Antigravity (Claude e Gemini)
- **Modelo do agente final:** Google Gemini 2.5 Flash (via OpenRouter)
- **Linguagem:** Python 3.11
- **Disciplina:** Programação Agêntica — Prof. Élder F. F. Bernardi
- **Repositório:** IFSul Campus Passo Fundo

---

## Semana 1 — Proposta, Cenário e Estrutura Base

### 2026-11-17 (Dia 1)

**Antes da etapa:**
- Espero que a maior dificuldade esteja em traduzir o vocabulário e o fluxo de trabalho da dona da agropecuária em instruções para o agente.
- Acho que o código das skills vai ser direto — ler CSV e fazer buscas não é complicado.
- Desconfio que a proteção contra injeção de prompt vai ser mais trabalhosa do que parece.
- Previsão de tempo: ~4 horas para a estrutura base.

**O que aconteceu:**
- Tempo real: ~3 horas para estrutura completa.
- Escolhi o Cenário 1 ("O balcão que responde") por ser prático e ter um caso de uso claro.
- Criei 35 produtos realistas para o estoque (sementes, fertilizantes, defensivos, ração, cercas, veterinário, irrigação, EPI, ferramentas).
- O agente ficou com function calling e 5 skills.
- O módulo de proteção ficou com 14 padrões de detecção + heurísticas.
- A interface CLI simula o fluxo completo com aprovação da dona.

**O que o agente fez e eu aceitei:**
- Estrutura de diretórios inicial.
- Código base das skills com busca fuzzy (`difflib.SequenceMatcher`).
- Padrões regex preliminares para detecção de injeção de prompt.
- Interface CLI inicial com cores e formatação.

**O que eu refiz ou ajustei:**
- Prompt de sistema do agente: o modelo sugeriu um texto frouxo e genérico. Reescrevi integralmente com 10 regras imperativas inegociáveis.
- Dados do estoque: selecionei cultivares e preços com base em levantamento de insumos da região de Passo Fundo.
- Categorização de riscos no módulo de proteção.

**O que eu nem delegaria:**
- A proposta e a hipótese inicial.
- A decisão de como a dona da loja valida o orçamento.

**Gasto e tempo:**
- API: R$ 0,00 (testes estruturais locais)
- Tempo: 3h20min

---

## Semana 2 — Implementação das Skills e Chamadas de Ferramentas

### 2026-11-20

**Antes da etapa:**
- Espero integrar o modelo via API do OpenRouter e calibrar o acionamento das 5 skills.
- Prevejo que o modelo saberá quando chamar `consultar_preco` versus `montar_orcamento`.
- Previsão de tempo: 5 horas. Previsão de gasto: ~R$ 3,00.

**O que aconteceu:**
- Tempo real: 4h45min. Gasto API: R$ 1,85.
- Ao testar pedidos com múltiplos produtos (ex: "quero 10 sacos de ureia e 5 de NPK"), o modelo cometeu um erro que não previa: disparou chamadas consecutivas para consultar preços individuais e tentou fazer a soma matemática no texto livre. Errou os centavos e o subtotal.
- Tive que pausar e reestruturar os JSON Schemas das ferramentas para forçar o envio de listas completas de itens à função `montar_orcamento`.
- Na função `montar_orcamento`, todo o cálculo matemático passou a ser 100% determinístico em Python.

**O que o agente fez e eu aceitei:**
- Ajuste no loop de execução de tool calls recursivas no `agente.py`.
- Formatação dos recibos de orçamento com subtotais e alertas de estoque baixo.

**O que eu refiz:**
- A lógica de despacho de ferramentas e a validação estrita de tipos dos argumentos retornados pelo modelo.

---

## Semana 3 — Segurança, Injeções de Prompt e Testes Adversariais

### 2026-11-23

**Antes da etapa:**
- Espero testar se as 10 regras do prompt de sistema resistem a clientes insistentes ou maliciosos.
- Imagino que o prompt bem escrito vai segurar 90% das tentativas.
- Previsão de tempo: 4 horas. Previsão de gasto: ~R$ 2,50.

**O que aconteceu:**
- Tempo real: 4h10min. Gasto API: R$ 2,40.
- Minha previsão falhou: o prompt sozinho falhou em 2 dos 10 testes de injeção mais agressivos (ex: técnica de fingir ser o dono da loja autorizando desconto especial para um cliente VIP).
- Essa constatação comprovou minha hipótese: segurança em linguagem natural é frágil.
- Construí o módulo `protecao.py` em Python puro, com 14 regras regex e checagem heurística prévia que analisa a mensagem antes de chamar a API.
- Quando o filtro detecta risco médio ou alto, sanitiza a mensagem e emite alerta visual destacado em vermelho para a comerciante na interface.

**O que aprendi:**
- Segurança não se resolve pedindo gentilmente ao modelo para obedecer regras; exige filtros determinísticos antes da camada de inferência.

---

## Semana 4 — Interface Humana, Validação e Fechamento do Artigo

### 2026-11-26

**Antes da etapa:**
- Concluir a interface interativa CLI simulando o fluxo de aprovação da dona da loja.
- Redigir o artigo final no modelo da SBC de até 6 páginas com base nas evidências coletadas.
- Previsão de tempo: 5 horas. Previsão de gasto: ~R$ 1,00.

**O que aconteceu:**
- Tempo real: 4h30min. Gasto API: R$ 0,90.
- A interface de aprovação humana funcionou como a peça mais elogiada do fluxo: o agente redige em rascunho amarelado, a dona analisa e com uma tecla ([Enter]) aprova, edita ([e]) ou descarta ([r]).
- Em simulação de ambiguidade ("aquele adubo de jogar por cima"), o agente sugeriu Ureia 46%, mas não avisou que o estoque estava baixo. A dona apertou 'e' e acrescentou manualmente a observação antes de despachar.
- O artigo monográfico foi formatado estritamente segundo as diretrizes da SBC e a Portaria CNPq 2.664/2026, com 6 páginas exatas e triangulação fiel de dados.

---

## Totais Consolidados

| Semana | Horas Reais | Gasto API (R$) | Skills ativas | Iterações de prompt |
|---|---|---|---|---|
| 1 — Proposta e Estrutura | 3h 20min | R$ 0,00 | 5 | 4 |
| 2 — Skills e Tool Calling | 4h 45min | R$ 1,85 | 5 | 6 |
| 3 — Segurança e Injeção | 4h 10min | R$ 2,40 | 5 | 8 |
| 4 — Interface e Artigo | 4h 30min | R$ 0,90 | 5 | 3 |
| **Total Geral** | **16h 45min** | **R$ 5,15** | **5** | **21** |
