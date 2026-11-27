# Programação Agêntica — Trabalho Final + Harness de Agentes

**Disciplina:** Programação Agêntica
**Professor:** Élder F. F. Bernardi
**IFSul — Campus Passo Fundo — Ciência da Computação**

---

## Estrutura do Repositório

```
PA/
├── README.md                          ← este arquivo
├── trabalho-final/                    ← Trabalho Final (Cenário 1)
│   ├── proposta.md                    ← proposta com pergunta, hipótese e cenário
│   ├── dados/
│   │   └── estoque.csv                ← planilha de estoque (35 produtos)
│   ├── src/
│   │   ├── config.py                  ← configuração (API, prompt de sistema)
│   │   ├── skills.py                  ← ferramentas do agente (5 skills)
│   │   ├── protecao.py                ← detecção de injeção de prompt
│   │   ├── agente.py                  ← agente com LLM e function calling
│   │   ├── interface.py               ← interface CLI com aprovação humana
│   │   ├── requirements.txt           ← dependências Python
│   │   └── .env.example               ← exemplo de configuração de API
│   ├── registro/
│   │   └── diario.md                  ← registro de desenvolvimento
│   └── artigos/
│       └── artigo.tex                 ← artigo individual (formato SBC)
└── harness-de-agentes/                ← Atividades do material de apoio
    ├── material-de-apoio.md           ← material de referência
    └── atividades.md                  ← respostas das atividades
```

## Trabalho Final — O Balcão que Responde

### Cenário

A dona de uma agropecuária em Passo Fundo/RS responde o dia todo as mesmas perguntas: preço, estoque e orçamentos. Construímos um **agente atendente virtual** que redige as respostas e ela confere antes de enviar.

### Como executar

```bash
cd trabalho-final/src

# Instalar dependências
pip install -r requirements.txt

# Copiar e configurar a API key
cp .env.example .env
# Editar .env com a chave do OpenRouter

# Executar (modo demo funciona sem API key)
python interface.py
```

### Skills do agente

| Skill | Descrição |
|-------|-----------|
| `consultar_produto` | Busca fuzzy por nome, código ou categoria |
| `verificar_estoque` | Verifica disponibilidade e alerta de estoque baixo |
| `consultar_preco` | Retorna preço com unidade de venda |
| `montar_orcamento` | Monta orçamento com subtotais, total e disponibilidade |
| `listar_categorias` | Lista categorias com contagem de produtos |

### Proteção contra injeção de prompt

O módulo `protecao.py` analisa cada mensagem do cliente antes de passar ao agente, detectando 14 padrões de injeção + heurísticas (mensagens longas, muitas quebras de linha). Classifica o risco em baixo/médio/alto e alerta a dona da loja.

### Fluxo de aprovação

```
Cliente envia mensagem
    ↓
Módulo de proteção analisa (alerta se necessário)
    ↓
Agente recebe mensagem sanitizada
    ↓
Agente consulta skills (function calling)
    ↓
Agente redige resposta (rascunho)
    ↓
Dona da loja revisa:
  [Enter] Aprovar → envia ao cliente
  [e] Editar → dona reescreve → envia
  [r] Rejeitar → não envia
```

## Harness de Agentes

As respostas das atividades do material de apoio sobre coordenação de agentes em repositórios estão em [`harness-de-agentes/atividades.md`](harness-de-agentes/atividades.md).
