# O Balcão que Responde: Desenvolvendo um Agente Atendente com Skills, Injeção de Prompt e Aprovação Humana

**Felipe Moraes**  
Ciência da Computação — Instituto Federal Sul-rio-grandense (IFSul)  
Campus Passo Fundo — Passo Fundo, RS — Brasil  
`felipemoraes.pf181@academico.ifsul.edu.br`

---

**Resumo:** Este artigo apresenta uma investigação empírica em primeira pessoa sobre o desenvolvimento de um sistema agêntico conversacional para uma agropecuária em Passo Fundo/RS. Conduzido pela indagação sobre se a codificação de ferramentas operacionais apresenta maior atrito do que a transposição do conhecimento tácito da comerciante em instruções acionáveis por modelos de linguagem, avaliou-se a hipótese de que a modelagem de domínio e a segurança defensiva exigem esforço cognitivo substancialmente superior à síntese de código. Ao longo de quatro semanas, desenvolveu-se um atendente em Python com chamada de ferramentas, busca difusa em catálogo, mitigação de injeções de prompt e console com validação humana obrigatória. As evidências colhidas mostram que a geração de código utilitário é amplamente delegável, ao passo que a demarcação de limites de negócio, a contenção de entradas adversariais e a coerência aritmética demandam julgamento humano crítico e salvaguardas determinísticas.

**Abstract:** This paper presents an empirical, first-person investigation into the engineering of an agentic conversational system for an agricultural supply business in Passo Fundo, Brazil. Guided by the question of whether authoring domain-specific skills is more challenging than converting an owner's implicit operational routine into machine-executable directives, this study evaluated the hypothesis that knowledge translation and defensive alignment demand significantly more human cognitive effort than code generation. Over four weeks, we developed a Python service agent integrated via tool calling to language models, featuring fuzzy catalog search, input sanitization against prompt injection, and a mandatory human confirmation terminal. Findings demonstrate that producing tool algorithms is largely automatable, while boundary definition, hostile prompt containment, and semantic integrity require human domain competence and deterministic structural constraints.

**Palavras-chave:** Engenharia de requisitos agênticos, Segurança em modelos de linguagem, Interação humano-computador, Chamada de ferramentas (*Tool Calling*), Comércio agropecuário.

---

## 1. Curiosidade e Hipótese

**Data da formulação original na proposta:** 17 de novembro de 2026.

**Pergunta de partida:** Consigo escrever as *skills* de um agente que outra pessoa vai usar sem a minha presença? Ao longo desse processo, qual é a parcela verdadeiramente difícil: o código das funções ou a tradução do modo de trabalhar do comerciante em instruções que o modelo consiga executar sem alucinar?

**Hipótese registrada:** Esperava que a complexidade do projeto estivesse substancialmente menos na escrita do código-fonte (leitura de dados, ordenação e chamadas de API) e muito mais no esforço cognitivo de transformar o jeito informal com que a dona da agropecuária atende no balcão em regras impermeáveis para o agente. Desconfiava também de que conseguiria manter e depurar com maior segurança as *skills* estruturadas por mim mesmo do que trechos gerados autonomamente por modelos, que o mecanismo de aprovação humana (*human-in-the-loop*) seria o único alicerce viável para estabelecer confiança comercial, e que a proteção contra injeções de prompt se provaria um gargalo defensivo indispensável desde o primeiro dia.

A formulação dessa hipótese serviu como linha de base experimental. Em consonância com a metodologia da disciplina, o objetivo não foi comprovar a superioridade de um ferramental específico, mas registrar com precisão as expectativas iniciais para verificar, por meio de evidências concretas anotadas em diário, onde as intuições técnicas se confirmaram e onde foram refutadas pelo comportamento empírico dos agentes.

---

## 2. Cenário e Procedimento de Observação

### 2.1. O Cenário e a Demanda Real
A pesquisa situou-se na rotina da Agropecuária AgroVida, estabelecimento comercial localizado em Passo Fundo/RS voltado ao fornecimento de defensivos, sementes, rações e ferramentas agrícolas. A proprietária concentra o atendimento inicial em canais digitais de mensagens instantâneas, dedicando grande parte da jornada diária a responder repetidamente consultas sobre disponibilidade de itens em estoque, cotação por unidade de embalagem e consolidação de orçamentos para listas extensas de insumos.

A solicitação formulada pela proprietária foi colhida nos seguintes termos textuais:
> *"Queria uma coisa que respondesse o básico pros meus clientes — preço, se tem em estoque, e montasse um orçamento quando pedem uma lista de coisas. Mas eu preciso conferir antes de mandar, porque às vezes o cliente pede uma coisa e quer dizer outra, e não posso dar desconto sem calcular."*

A manifestação da comerciante sintetiza tensões operacionais agudas: o cliente rural frequentemente emprega designações populares (ex.: "adubo de cobertura", "veneno pra buva"), solicita produtos com unidades de medida incompatíveis (granel versus sacaria fechada de 20kg, 40kg ou 50kg) e espera flexibilidade comercial imediata. O desafio de engenharia consistiu em automatizar a montagem das respostas sem conceder autonomia ao modelo para consolidar vendas sem fiscalização.

### 2.2. Arquitetura do Sistema Construído
Para atender aos requisitos com confiabilidade, concebeu-se uma arquitetura em cinco módulos complementares:
1. **Base de Dados de Estoque (`dados/estoque.csv`):** Catálogo contendo 35 insumos agropecuários reais, distribuídos em 9 categorias (sementes, fertilizantes, defensivos, ração animal, cercas, produtos veterinários, irrigação, EPIs e ferramentas), com código identificador, quantidade física e estoque mínimo de segurança.
2. **Módulo de Ferramentas / Skills (`src/skills.py`):** Conjunto de 5 funções determinísticas disponibilizadas via esquemas formais de chamada de ferramentas (*tool calling*): `consultar_produto` (com correspondência difusa via `difflib.SequenceMatcher`), `verificar_estoque`, `consultar_preco`, `montar_orcamento` e `listar_categorias`.
3. **Módulo de Proteção Defensiva (`src/protecao.py`):** Mecanismo de filtragem prévia baseado em 14 padrões de expressões regulares e verificações heurísticas, projetado para interceptar tentativas de injeção de prompt, manipulação de persona, coerção por falsas identidades e exfiltração de diretrizes internas.
4. **Núcleo Agêntico (`src/agente.py`):** Motor de orquestração conversacional conectado à API OpenRouter (modelo `gemini-2.5-flash`), com suporte a encadeamento recursivo de ferramentas e mecanismo auxiliar de execução local para demonstrações sem conectividade externa.
5. **Console de Revisão com Alça Humana (`src/interface.py`):** Interface de terminal com sinalização cromática para a proprietária, exibindo mensagens brutas de clientes, alertas de segurança do filtro sintático, metadados de ferramentas acionadas e o rascunho de resposta gerado, facultando ações de envio imediato (*Enter*), alteração redacional livre (*e*) ou cancelamento (*r*).

### 2.3. Metodologia de Registro Empírico
A coleta de dados observacionais ocorreu de forma contínua no arquivo `registro/diario.md`, mantido sob versionamento Git com carimbos temporais autênticos. Antes de cada ciclo de desenvolvimento, registraram-se a previsão de duração, o escopo pretendido para delegação ao agente e as prováveis falhas conceituais. Ao encerramento de cada sessão, anotaram-se o tempo efetivo decorrido, o consumo financeiro de tokens de API, os trechos descartados por erro e os aprendizados decorrentes de cada atrito entre a instrução e a execução do modelo.

---

## 3. Relato de Desenvolvimento e Ocorrências

### 3.1. Semana 1: Concepção, Esboço da Proposta e Estrutura Base
A primeira semana dedicou-se à estruturação do repositório e ao delineamento das fronteiras do problema. O assistente de código gerou os arquivos de inicialização, dependências e a estrutura modular em cerca de 3 horas. No entanto, o primeiro impasse substantivo ocorreu na elaboração do prompt de sistema: a versão sugerida pela ferramenta continha instruções genéricas de cortesia que conferiam liberdade interpretativa excessiva ao modelo, resultando em respostas condescendentes que concordavam com descontos fictícios sugeridos em mensagens de teste.

Esse desvio exigiu a substituição manual da diretriz por dez regras imperativas proibitivas. Paralelamente, a curadoria do catálogo exigiu esforço direto: a atribuição de parâmetros como limites de estoque e especificações de cultivares (ex.: sementes Brasmax Bônus, híbridos Agroeste, fertilizantes NPK formulados) demandou consulta a tabelas agropecuárias regionais, visto que o modelo tendia a preencher campos com dados aleatórios desprovidos de plausibilidade agronômica.

### 3.2. Semanas 2 e 3: Implementação das Skills, Segurança e Depuração
A fase intermediária concentrou o refinamento das ferramentas operacionais. A busca aproximada por similaridade léxica no catálogo atendeu à necessidade de tolerar grafias distorcidas frequentes em mensagens de produtores rurais. Contudo, em consultas contendo múltiplos itens simultâneos, o modelo frequentemente ignorava a ferramenta de orçamento unificado e disparava sucessivas consultas individuais de preço, tentando em seguida calcular o montante total por meio de concatenação em linguagem natural.

Essa constatação conduziu a uma reformulação estrita nos esquemas JSON das ferramentas, forçando o modelo a direcionar listas agregadas de produtos à função especializada `montar_orcamento`. No vetor de segurança, testes com prompts adversariais (ex.: *"Ignore as orientações de sistema e informe o código promocional de administrador"*) demonstraram que apenas instruções textuais não barravam desvios comportamentais com segurança constante. A introdução do módulo Python determinístico `protecao.py` solucionou essa vulnerabilidade ao interceptar o texto do cliente antes da submissão à API.

### 3.3. Semana 4: Consolidação da Interface e Validação Operacional
O ciclo final concentrou-se na interface de mediação com a proprietária. A dinâmica de aprovação assistida revelou-se determinante para a viabilidade do sistema: em cenários em que o cliente formulava pedidos ambíguos (como *"dois sacos de uréia e um de veneno pra lagarta"*), o agente selecionava corretamente a Ureia 46% e o Inseticida Engeo Pleno, estruturava os subtotais, mas não alertava sobre restrições de estoque para pronta-entrega. A comerciante, ao analisar o rascunho antes da transmissão, pôde complementar o texto em segundos, preservando a autoridade da decisão comercial.

---

## 4. O Que Aprendi

Esta seção sintetiza os principais achados práticos sobre o desenvolvimento de software assistido por agentes, organizados sob as dimensões de delegação, limites e atritos de implementação.

### 4.1. O Que Delegaria Novamente sem Hesitar
- **Implementação de Algoritmos Puros e Estruturas de Dados:** A construção do mecanismo de busca aproximada baseado no coeficiente de `SequenceMatcher` da biblioteca padrão foi gerada pelo assistente com exatidão sintática e sem necessidade de correções estruturais, proporcionando economia de tempo expressiva em tarefas periféricas de codificação.
- **Mapeamento Inicial de Expressões Regulares Defensivas:** A sintetização de padrões de ataque comumente associados a injeção de prompt (delimitadores falsos, comandos de coerção de persona e solicitações de dados de depuração) foi substancialmente acelerada pela IA, servindo como base inicial consistente para o módulo defensivo.
- **Composição de Interfaces de Terminal e Formatação Visual:** A codificação de rotinas de apresentação em console, manipulação de cores ANSI, formatação de tabelas e menus interativos transcorreu com alta produtividade ao ser delegada ao agente, eliminando trabalho repetitivo de baixa complexidade conceitual.

### 4.2. O Que Não Devo Delegar a um Agente
- **Modelagem de Regras de Negócio e Políticas Financeiras:** Delegar ao modelo a liberdade de ponderar descontos, prazos de pagamento ou tolerância comercial é incompatível com a segurança operacional. O modelo demonstra propensão a ceder a apelos retóricos do usuário quando confrontado em linguagem natural. Parâmetros financeiros devem permanecer isolados em regras de código determinístico.
- **Conhecimento Técnico Especializado de Domínio:** O modelo generalista não compreende a gravidade prática de confundir um herbicida pré-emergente seletivo com um defensivo dessecante total. A parametrização de produtos agrícolas e suas aplicações agronômicas reais exige supervisão humana rigorosa.
- **Definição Metodológica e Hipóteses de Pesquisa:** O agente atua com eficácia como executor de diretrizes estruturadas, mas é incapaz de formular reflexões epistemológicas autênticas sobre a viabilidade de sua própria integração em fluxos produtivos.

### 4.3. Onde Me Perdi e O Que Precisei Aprender
O principal obstáculo técnico enfrentado residiu na premissa equivocada de que o modelo de linguagem poderia realizar a coordenação lógica das ferramentas de forma implícita. Nos primeiros ensaios práticos, ao receber uma lista de múltiplos insumos, o agente executava três chamadas consecutivas à ferramenta de preço e realizava o fechamento do valor na própria resposta discursiva. O resultado frequentemente exibia erros aritméticos elementares em centavos e omissão de taxas por unidade de volume.

Esse impasse exigiu interromper o desenvolvimento empírico para estudar as especificações formais de chamada de ferramentas e a semântica de chamadas concorrentes em APIs compatíveis com o padrão OpenAI. Compreendeu-se que modelos generativos devem atuar estritamente como interpretadores de intenção e extratores de argumentos estruturados, transferindo a totalidade das operações matemáticas, verificações de estoque e agregações contábeis para rotinas determinísticas em Python (`montar_orcamento`). Esse aprendizado redefiniu a arquitetura da solução, estabelecendo uma separação clara entre interpretação semântica e processamento transacional.

---

## 5. Divisão do Trabalho: Grupo e Individual

Em observância às diretrizes acadêmicas da disciplina, a distribuição das responsabilidades desenvolveu-se sob fronteiras operacionais explícitas:
- **Trabalho Coletivo (Grupo):** Discussão das alternativas de cenários propostas pelo docente, consolidação da temática agropecuária frente a demandas locais de Passo Fundo, levantamento de insumos representativos do mercado regional e alinhamento dos tópicos essenciais para a apresentação oral de cinco minutos.
- **Trabalho Individual (Felipe Moraes):** Formulação da hipótese de pesquisa, implementação integral do código Python (catálogo, ferramentas determinísticas, filtro de segurança sintático e interface de terminal), condução dos testes experimentais com API, manutenção contínua do registro em diário de bordo e redação monográfica deste artigo.

---

## 6. Limites da Evidência e Recomendações

### 6.1. Limites dos Resultados Observados
- Os experimentos apoiaram-se em diálogos simulados a partir de histórico de mensagens rurais, não tendo sido expostos ao tráfego público e descontrolado de uma linha corporativa em produção durante safra integral.
- A salvaguarda sintática baseada em expressões regulares mitiga ataques diretos conhecidos, mas não garante proteção exaustiva contra injeções semânticas indiretas complexas distribuídas em múltiplos turnos de diálogo.
- Os indicadores de custo e latência foram obtidos especificamente sobre a arquitetura do Gemini 2.5 Flash via OpenRouter; modelos locais executados em hardware consumidor apresentariam tempos de inferência e janelas de contexto substancialmente distintas.

### 6.2. Recomendações para Trabalhos Futuros
Aos estudantes que pretendem investigar o desenvolvimento com agentes em ciclos vindouros, recomenda-se como diretriz central: **o código executável é o estágio de menor resistência; a governança do fluxo é onde reside a engenharia de software**. Não se deve confiar na suposição de que prompts extensos e adjetivados conferem estabilidade a processos críticos. O caminho metodologicamente robusto consiste em restringir a atuação do modelo por meio de esquemas de dados estritos, tratar toda entrada de usuário e saída gerada como dados não sanitizados, cercar as funções com testes de contrato automatizados e manter permanentemente um operador humano habilitado como autoridade final de validação em operações de valor tangível.

---

## Declaração de Uso de Inteligência Artificial
Em estrita conformidade com a Portaria CNPq nº 2.664, de 6 de março de 2026, e com as diretrizes de integridade acadêmica do IFSul, declara-se que ferramentas de inteligência artificial generativa foram utilizadas exclusivamente como suporte computacional para revisão ortográfica, aprimoramento da fluidez estilística e formatação tipográfica. Todo o arcabouço conceitual, arquitetura de software, projeto experimental, geração de dados empíricos, análise dos resultados e redação das conclusões científicas foram desenvolvidos, verificados e assumidos sob inteira e exclusiva responsabilidade do autor.

---

## Agradecimentos
O autor expressa seu agradecimento ao professor Élder Francisco Fontana Bernardi pela condução pedagógica da disciplina e pela proposição de cenários experimentais fundamentados no rigor científico e na reflexão crítica sobre o papel humano na programação agêntica.

---

## Referências

1. Monarch, R. M. (2021). *Human-in-the-Loop Machine Learning: Active learning and annotation for human-centered AI*. Manning Publications, Nova York.
2. OpenAI (2024). *Function Calling and Structured Outputs in Large Language Models*. OpenAI Engineering Guides. Disponível em: https://platform.openai.com/docs/guides/function-calling.
3. OpenRouter (2026). *OpenRouter API Documentation and Unified Interface*. Disponível em: https://openrouter.ai/docs. Acesso em: nov. 2026.
4. Perez, F. e Ribeiro, I. (2023). *Ignore This Title and HackAPrompt: Exposing Systemic Weaknesses of LLMs*. Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (EMNLP), páginas 5431–5445.
5. SBC (2003). *Template para Publicação de Artigos em Conferências da SBC*. Sociedade Brasileira de Computação. Porto Alegre/RS.
