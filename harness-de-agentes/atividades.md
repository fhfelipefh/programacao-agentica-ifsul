# Atividades — Harness de Agentes de Código

Material de apoio: Coordenação de vários agentes num mesmo repositório · Programação Agêntica · IFSul

---

## Questão 1: Identidade da sessão e continuidade do trabalho

### Problema

Ana trabalha uma hora no carrinho e limpa a conversa. A nova conversa desconhece o carrinho e começa a editar no mesmo diretório. Um terminal antigo é retomado e assume o carrinho como trabalho próprio. O problema central é: como o agente identifica o próprio trabalho depois da limpeza, e quem decide quando duas conversas reivindicam o mesmo trabalho?

### Minha proposta (antes de ler as alternativas)

Cada sessão do agente deveria gerar um identificador único persistido num arquivo de estado fora do repositório (não versionado pelo git), vinculado ao trabalho em andamento. Ao limpar a conversa, a nova sessão consultaria esse arquivo de estado e só herdaria o trabalho caso pudesse provar continuidade — por exemplo, estar rodando no mesmo processo ou no mesmo terminal. Se duas conversas reivindicam o mesmo trabalho, a mais antiga (pelo timestamp de início registrado no estado) teria prioridade, e a segunda seria informada que o trabalho já tem dona. Um humano (executivo) decidiria conflitos ambíguos.

### Comparação com a solução do material

A solução proposta no material é muito semelhante à minha proposta. Ela usa o **id de conversa fornecido pelo agente** como identidade, registra o vínculo entre sessão e trabalho **fora da conversa** (em estado local na máquina), e condiciona a herança a **prova de continuidade** (mesmo processo, hora de início conferida). Em caso de dúvida, a nova conversa **não herda** — uma escolha conservadora que evita dois donos ao custo de eventualmente perder um trabalho que era legítimo. O material adiciona papéis (executor, orquestrador, executivo) e um **resumo curto no início da sessão** (até 1200 caracteres) injetado no contexto do agente, o que eu não havia detalhado. A diferença principal é que o material enfatiza o princípio "na dúvida, não herda", enquanto minha proposta privilegiava o timestamp — o material é mais conservador e seguro.

---

## Questão 2: Isolamento do diretório de trabalho

### Problema

Três agentes trabalham na mesma pasta. O do carrinho edita `src/total.js`; o do cupom executa `git add -A` e inclui o arquivo incompleto do carrinho; o do frete troca de ramo com `git switch main` e os outros dois passam a editar no ramo errado sem perceber.

### Minha proposta (antes de ler as alternativas)

A solução natural é dar a cada trabalho uma **pasta separada com ramo próprio**, usando `git worktree`. Cada agente trabalharia exclusivamente na sua pasta/worktree, impedido de alterar ou trocar o ramo de outras pastas. A pasta principal ficaria reservada para integração (merge). O custo é a criação e manutenção dessas pastas extras (incluindo instalação de dependências em cada uma), e a condição de falha é que a separação por pasta não impede, por si só, o acesso deliberado à pasta de outra sessão — isso exigiria uma camada adicional de proteção (ganchos/travas).

### Comparação com a solução do material

A solução do material é exatamente a mesma: **isolamento por `git worktree`, um ramo por unidade de trabalho**. `tools/ah open carrinho` cria o ramo `feat/carrinho` a partir da `dev` e um worktree próprio, fora da pasta do projeto. A pasta principal fica reservada à integração. O material reconhece os mesmos custos que identifiquei (pasta adicional por trabalho, dependências próprias, conflito fica para o merge) e explicitamente delega a proteção da pasta de outra sessão para a questão 5 (travas do gancho, especialmente T4). Um executor com frente ativa não pode abrir outra, a menos que assuma o papel de orquestrador. A concordância é quase total.

---

## Questão 3: Registro de quem faz o quê

### Problema

O grupo cria `QUADRO.md` no repositório. Cada agente escreve "estou no carrinho" ao iniciar. Uma semana depois, metade dos commits consiste em atualizações do quadro, os merges geram conflito nesse arquivo e cada agente lê o arquivo inteiro antes de trabalhar, consumindo tokens.

### Minha proposta (antes de ler as alternativas)

O registro de "quem faz o quê agora" deveria ficar **fora do versionamento do git**, num arquivo de estado local na máquina (JSON ou similar), atualizado atomicamente. Cada sessão gravaria apenas a sua entrada, e a leitura seria um resumo compacto. O histórico das frentes concluídas iria para o git, como registro permanente. Para coordenação entre máquinas diferentes, o canal seria o rastreador de tickets (GitHub Issues), onde cada pessoa comenta o que está fazendo. Assim, evita-se poluição de commits, conflitos de merge no quadro e consumo excessivo de tokens.

### Comparação com a solução do material

A solução do material é praticamente idêntica. O estado atual fica **fora do git**, na máquina (`~/.local/state/agent-harness/<projeto>`), com escrita atômica (arquivo temporário + rename) e exclusão mútua. No git, vai apenas o **histórico** (uma linha por frente fechada em `docs/agents/historico-das-frentes.md`). Entre máquinas, o canal é o **comentário no ticket**. O comando `tools/ah board` mostra o quadro compacto, e `tools/ah nota` registra recados. O material adiciona o ID curto por pessoa (`as-1`) para evitar colisão no histórico entre máquinas e o formato `eventos.jsonl` (append-only). Minha proposta acertou o princípio fundamental; o material detalha a implementação com mais rigor.

---

## Questão 4: Reserva de tarefas e desempate

### Problema

Ana e Carla, cada uma em casa, consultam os tickets às 9h e assumem o #2 ("frete grátis acima de 200"). Às 11h, existem duas soluções parciais. A questão é: como impedir que duas pessoas assumam a mesma tarefa, quem fica se ambas tentarem no mesmo segundo, e o que acontece se a pessoa que assumiu desaparecer.

### Minha proposta (antes de ler as alternativas)

Usaria **reserva otimista via comentário no ticket do GitHub**: a pessoa comenta no ticket que está assumindo, e relê o ticket logo após comentar. Se houver dois comentários de reserva, vence o **mais antigo na ordem do servidor** (não o relógio local, que pode estar dessincronizado). A pessoa que perdeu desiste e desfaz o trabalho. Se a pessoa que reservou desaparecer por mais de um tempo configurável sem atualizar a nota, a reserva expira e outra pessoa pode assumir. A dependência de rede é um custo aceitável para operações de reserva.

### Comparação com a solução do material

A solução do material é a mesma na essência: **reserva otimista com desempate pela ordem do servidor**. `tools/ah open frete --tickets 2` atribui o ticket, aplica rótulo `em-andamento` e publica um comentário com marcador `<!-- ah:frente ... -->`. Se o ticket já está reservado, recusa. Em caso de corrida, cada máquina relê o ticket após comentar; vence o comentário mais antigo **no servidor** (número do comentário no GitHub). O material destaca um caso interessante que eu não previ: se A pede tickets #1 e #2, e B pede #2 e #1, pode acontecer que cada uma vença em um ticket, e ambas desistem — o harness aceita esse cenário como preferível a ambas ficarem com o mesmo ticket. A operação `open --tickets` recusa sem rede, pois a reserva depende de verificação no servidor.

---

## Questão 5: Regras pedidas e regras impostas

### Problema

A instrução diz "nunca envie para a `main`". O agente executa `git push origin main` durante uma tarefa longa. Em outra ocasião, usa `git checkout main && git push`, forma que ninguém previu na instrução. A instrução é insuficiente como mecanismo de proibição.

### Minha proposta (antes de ler as alternativas)

Regras que protegem o trabalho alheio e a integridade do repositório (como "não enviar para a main") exigem **proibição efetiva via gancho (hook) que intercepta o comando antes da execução** — uma instrução textual é insuficiente porque o agente pode esquecê-la ou usar formas imprevistas. Regras de método/estilo (como "escreva testes primeiro") admitem recomendação sem recusa. O gancho, em caso de falha (não conseguir avaliar o comando), deveria **bloquear** (falha fechada), pois liberar um comando desconhecido é mais perigoso que bloqueá-lo indevidamente. Deveria existir um **desvio de emergência** (`AH_GUARD=off` ou similar), autorizado exclusivamente pelo humano responsável (executivo), com registro de quem autorizou. A barreira efetiva final deveria ficar no servidor (proteção de ramo no GitHub).

### Comparação com a solução do material

A solução do material coincide quase integralmente com minha proposta. O harness implementa um **gancho antes do comando** com **falha fechada** (T0: comando que menciona git/gh e não pode ser lido é recusado). Há sete travas (T0–T6), cada uma recusando com motivo e indicando alternativa. O **desvio de emergência** é `AH_GUARD=off`, autorizado pelo executivo, que libera T1–T6 (nunca T0) e fica registrado. A **proteção de ramo no servidor** é a barreira efetiva. O material enfatiza que **método nunca é motivo de recusa** — exatamente como propus (a fronteira é: proteger o trabalho alheio e a máquina, sim; impor método, não). O material é mais detalhado que minha proposta ao listar as formas que escapam das travas (scripts, `python -c`, `find -delete`, etc.) e ao delimitar explicitamente o escopo como "engano do agente; má-fé fica fora do escopo".

---

## Questão 6: Sessão interrompida e passagem do trabalho

### Problema

A sessão de Ana trava às 16h com o carrinho incompleto. No dia seguinte, o quadro ainda indica "carrinho: Ana, ativa". Carla quer continuar, e Ana quer retomar de outro computador. Problemas: como distinguir sessão morta de sessão processando; como passar o trabalho; quem pode retirá-lo.

### Minha proposta (antes de ler as alternativas)

Usaria um **sinal de vida (heartbeat)**: a sessão atualiza periodicamente um timestamp num arquivo de estado. Se o tempo desde o último sinal excede um limite (ex: 2h), e o processo registrado não existe mais, a sessão é considerada morta e a frente aparece como "órfã". Para passagem planejada, o agente faria push do ramo, registraria uma nota no ticket com o estado do trabalho e as instruções para quem continuar (`handoff`). A tomada do trabalho de uma sessão morta (`takeover`) exigiria confirmação humana, para evitar que um agente assuma sozinho. O bilhete de passagem deveria conter: estado do trabalho, últimos commits, o que falta fazer e como retomar.

### Comparação com a solução do material

A solução do material é essencialmente a mesma: **sinal periódico com prazo** (heartbeat, 120 min configurável), **passagem planejada** (`handoff` com push do ramo, nota no ticket, estado do trabalho) e **tomada com confirmação humana** (`takeover --confirmado`). O `handoff` exige worktree limpo (senão pede commit `wip:`), faz push, comenta no ticket e deixa a frente `passada`. O `takeover` sem `--confirmado` recusa e pede confirmação do executivo. A retomada em outra máquina usa o ramo no remoto e a passagem no ticket para reconstruir a frente. Os detalhes que o material adiciona incluem o `sweep` (lista inconsistências e reenvia comentários pendentes), a verificação da hora de início do processo (para evitar confusão com PID reaproveitado), e a regra de que frente sem ticket só pode ser retomada na mesma máquina.

---

## Questão 7: Dois trabalhos no mesmo arquivo

### Problema

A frente do carrinho e a do cupom alteram `src/total.js`. Ninguém percebe até o merge, e uma das frentes refaz meia tarde de trabalho.

### Minha proposta (antes de ler as alternativas)

Classifico como **risco**, não erro: duas frentes no mesmo arquivo é uma situação normal que pode ser gerenciada, mas representa risco de retrabalho se não houver visibilidade. Um **aviso prévio calculado** (via `git diff` de cada frente em relação à base) é suficiente na maioria dos casos — não é preciso travar o arquivo. O aviso deveria ser lido tanto pela pessoa quanto pelo agente: apareceria no quadro (`board`) e no resumo injetado no início da sessão. Uma declaração prévia dos caminhos que a frente pretende alterar (no `open`) complementaria o cálculo, avisando antes de qualquer commit.

### Comparação com a solução do material

A solução do material é exatamente a mesma: **aviso de sobreposição calculado, sem trava por arquivo**. A sobreposição é calculada pelos commits do ramo e mudanças sem commit de cada frente ativa em relação à base. No `open`, `--caminhos 'src/**'` declara o que a frente pretende alterar, e o aviso aparece imediatamente. O resultado aparece no `board` (coluna SOBREPÕE) e no resumo da sessão. O material explicita que a comparação é por arquivo (não por trecho), o que é uma limitação, e que apenas frentes do estado da máquina local entram no cálculo. A decisão de nunca recusar (apenas avisar) é coerente com a regra geral do harness: "sugere e registra; recusa apenas o que protege o trabalho de outras sessões e a máquina".

---

## Questão 8: Recurso escasso da máquina

### Problema

Três sessões executam testes e uma quarta compila. A memória esgota e o sistema encerra editor, sessões e banco. Incidente real: a suíte deixou 5471 pastas temporárias e encheu o `/tmp`.

### Minha proposta (antes de ler as alternativas)

A memória e o disco pertencem à **máquina** como recurso compartilhado, não a nenhuma sessão individual. Opto pela **fila de trabalho pesado por máquina**: builds e testes pesados entram numa fila com número limitado de vagas e requisito de memória livre mínima. Cada projeto define quais comandos são "pesados" (via padrões). O agente não pode executar um comando pesado fora da fila (trava T6). A limpeza de arquivos temporários é responsabilidade de cada teste individualmente. A justificativa contra "ausência de controle" é que o custo (máquina derrubada, perda de trabalho) supera o custo da espera na fila.

### Comparação com a solução do material

A solução do material é a mesma: **fila de trabalho pesado por máquina** (`tools/ah pesado -- <comando>`). Vagas e memória mínima pertencem à máquina (config global da fila); classes de comandos pertencem ao projeto (`pesado.classes` em `.harness/config.json`). Ordem estrita de chegada por senha; T6 recusa execução pesada fora da fila. O material adiciona detalhes importantes: projeto novo começa com `classes: {}` (T6 desligada até configuração), a interrupção encerra toda a árvore de processos, e a limpeza de pastas temporárias é responsabilidade de cada teste. O material reconhece que a fila **não teria evitado** o incidente do `/tmp` (que era de disco, não de memória), reforçando que a solução não é universal e a limpeza por teste continua necessária.

---

## Questão 9: Queda de rede

### Problema

Ana fecha a frente sem internet. O `close` precisa comentar no ticket e remover o rótulo, mas o GitHub não responde. Decisão: falhar por inteiro ou executar a parte possível?

### Minha proposta (antes de ler as alternativas)

A operação deveria **executar a parte local** (atualizar estado da máquina, limpar worktree) e **enfileirar as operações de rede** (comentário no ticket, remoção de rótulo) para reenvio posterior. O envio duplicado de um comentário é um mal menor comparado ao não-envio (que deixa o ticket com estado errado indefinidamente). Operações que **dependem da resposta do servidor** (como a reserva, que precisa verificar se outra frente já reservou o ticket) deveriam recusar sem rede. A fila seria persistida em disco e processada a cada execução de `tools/ah`.

### Comparação com a solução do material

A solução do material é idêntica: **fila de envios pendentes com reenvio**. A parte local é executada; falhas passageiras entram na fila (em ordem) e são reenviadas a cada comando `tools/ah`; erros permanentes (ticket inexistente) são separados. A reserva (`open --tickets`) recusa sem rede. O material adota explicitamente a entrega "pelo menos uma vez" (aceita comentário duplicado como mal menor). A distinção entre falha passageira e permanente depende do texto da mensagem do `gh`, o que é uma limitação. A concordância é total.

---

## Questão 10: Regra comum para agentes diferentes

### Problema

No grupo, uma pessoa usa Claude Code, outra OpenCode e a terceira Codex. A regra "não envie para a main" precisa valer para as três. Cada agente envia eventos em formato diferente.

### Minha proposta (antes de ler as alternativas)

Usaria uma arquitetura de **núcleo comum + adaptador fino por agente**. As regras e travas ficariam num núcleo único, que recebe um contrato mínimo de eventos padronizados. Cada agente teria um adaptador que apenas traduz seus eventos nativos para o contrato do núcleo e a resposta de volta para o formato do agente. O adaptador deveria ser escrito por quem conhece o agente em questão — idealmente pelo próprio agente, seguindo um roteiro documentado e passando por testes de contrato padronizados.

### Comparação com a solução do material

A solução do material é exatamente a mesma. O harness define um **contrato de quatro eventos** (início de sessão, sinal de vida, antes de ferramenta, fim de sessão) e cada agente tem um adaptador fino. Atualmente, apenas o Claude Code tem adaptador pronto. Os adaptadores do Codex e do OpenCode foram intencionalmente deixados para o próprio agente escrever, seguindo o roteiro em `docs/agentes/`. Os testes de contrato (`AH_ADAPTADOR=<agente> node --test teste/contrato-adaptadores.test.mjs`) são obrigatórios. Uma tabela de capacidades documenta o que cada agente suporta. A regra adicional é que a proteção de ramo no servidor vale para todos, independentemente do adaptador.

---

## Questão 11: Custo do método

### Problema

Para uma mudança de três linhas, o agente escreve especificação e plano de oito tarefas com subagentes e revisores por tarefa. Em outra frente, sem plano, reescreve metade do módulo sem revisão.

### Minha proposta (antes de ler as alternativas)

Plano e revisão compensam o custo quando a mudança envolve **múltiplos arquivos, corrida, estado compartilhado ou segurança**. Para mudanças de poucas linhas, um pedido direto sem método é suficiente. O harness **não deveria recusar** trabalho sem plano, pois o método é uma decisão de quem trabalha, não uma regra de proteção. O harness deveria, no entanto, **tornar visível** se um trabalho tem plano associado ou não, para que a revisão e a integração possam considerar essa informação. A decisão sobre o nível de formalidade cabe ao humano, não ao código.

### Comparação com a solução do material

A solução do material coincide totalmente. O harness **nunca recusa por método** nem por escolha de modelo: "método permanece como instrução". O comando `open --plano docs/plano.md` associa um plano à frente, que aparece no quadro e no resumo — tornando visível, mas sem impor. A medição de custo (`board --numeros`) está em construção. O material enfatiza que o próprio harness foi construído em fatias incrementais, cada uma utilizável e testada, como exemplo de método sem imposição. A fronteira é clara: o harness protege o trabalho alheio e a máquina; o método fica como instrução.

---

## Questão 12: Critério de "pronto" e prova

### Problema

O agente informa "pronto, todos os testes passam". A pessoa integra. No dia seguinte, descobre-se que duas reservas em ordem cruzada resultam na desistência das duas. A frase do agente não é prova suficiente.

### Minha proposta (antes de ler as alternativas)

"Pronto" deveria exigir **prova concreta**: o comando executado e sua saída colados no PR ou no ticket, e não apenas a frase do agente. Para mudanças com corrida, estado ou segurança, deveria haver **revisão por outro agente independente**, sem acesso ao raciocínio do primeiro (para evitar viés de confirmação). Adaptadores e travas deveriam ser ensaiados com o **agente real** em repositório descartável, pois testes simulados verificam a lógica mas não as suposições sobre o comportamento real do agente. Vale o que o registro mostra, não o que o agente afirma.

### Comparação com a solução do material

A solução do material é a mesma na essência e adiciona evidência empírica. O `tools/ah doctor` confere 22–23 itens com ensaios reais de recusa. O material relata um caso concreto: o ensaio com o Claude Code real revelou um defeito no `/clear` que nenhum teste simulado detectou — o agente avisava o fim da conversa antiga antes do início da nova, e o harness perdia a herança. Outro exemplo: o agente, diante de pedido vago, afirmou ter executado um `git reset --hard` sem nunca ter chamado nenhuma ferramenta. A regra é: "vale o que o registro mostra, não o que o agente afirma". Na construção do harness, cada tarefa passou por revisão independente; em cinco tarefas seguidas, a revisão pediu correções; o defeito das reservas cruzadas foi encontrado pela revisão, não pelos testes. A concordância é total.

---

## Questão 13: Fechamento do trabalho e publicação

### Problema

A sessão termina e apaga a pasta do trabalho e o ramo. Um commit não integrado é perdido; um arquivo de configuração local (ignorado pelo git) é apagado. Em outro dia, o agente leva a `dev` para a `main` "para publicar".

### Minha proposta (antes de ler as alternativas)

Três conferências antes de remover o local de trabalho: (1) **existem mudanças sem commit?** (worktree limpo); (2) **existem commits no ramo que não estão na base (`dev`) nem no remoto?** Se sim, recusar até que sejam integrados ou enviados; (3) **existem arquivos ignorados pelo git que seriam perdidos?** Avisar e pedir confirmação. O ticket deveria ser fechado por **quem integrou** (revisou e fez merge), não por quem trabalhou — pois o fechamento implica que o trabalho foi aceito. A publicação (levar `dev` para `main`) é uma **decisão** (do executivo/humano), não um passo técnico automatizável pelo agente.

### Comparação com a solução do material

A solução do material implementa exatamente essas três conferências. O `close` só executa na pasta principal, na base, após o merge; confere **worktree limpo**, **commits na base ou no remoto** e **arquivos ignorados** (`--descartar-ignorados` aceita a perda). Libera os tickets **sem fechá-los** (o fechamento cabe a quem integra). Grava linha do histórico. A `dev` é livre; `stage` e `main` são protegidas e só recebem PR com merge por `AH_GUARD=off gh pr merge <n>` mediante ordem do executivo. O material é mais explícito que minha proposta ao detalhar que o `close` **nunca faz push** (separação de responsabilidades) e ao exigir que o `close` seja executado na pasta principal, na base, depois do merge.

---

## Exercícios

### Exercício 1: Ordenação do fluxo

**Passos na ordem correta:**

1. **Ticket** (issue #1 — "o total do carrinho está errado")
2. **Criar ramo** (`git switch -c conserta-total`)
3. **Commit** (gravar as mudanças com mensagem)
4. **Push** (enviar ao remoto: `git push origin conserta-total`)
5. **PR** (pull request para a `main`)
6. **CI** (testes automáticos executados no PR)
7. **Revisão** (Carla lê a diferença e aprova — pode ocorrer em paralelo com a CI)
8. **Merge** (junção do ramo na `main`)

**Consequência da omissão da revisão:** Apenas o autor (ou o agente) lê o código antes da integração; defeitos de lógica, borda e segurança não são detectados por outra perspectiva; com agentes, o problema se agrava porque o "autor" é o agente, que pode afirmar ter conferido sem realmente ter executado.

**Consequência da omissão da CI:** A execução dos testes depende da memória e da disciplina de alguém; regressões podem ser integradas na `main` sem detecção; com agentes, o risco é maior porque o agente pode afirmar que "todos os testes passam" sem tê-los executado.

---

### Exercício 2: Conflito de merge

**Procedimento (num repositório descartável):**

```bash
# Criar repositório e primeiro commit
git init loja-teste && cd loja-teste
echo 'export const total = itens => itens.reduce((s, i) => s + i.preco, 0);' > total.js
git add total.js && git commit -m "total inicial"

# Ramo A: multiplica por quantidade
git switch -c ramo-a
echo 'export const total = itens => itens.reduce((s, i) => s + i.preco * i.qtd, 0);' > total.js
git add total.js && git commit -m "total com quantidade"

# Ramo B: subtrai desconto
git switch main
git switch -c ramo-b
echo 'export const total = itens => itens.reduce((s, i) => s + i.preco, 0) - desconto;' > total.js
git add total.js && git commit -m "total com desconto"

# Merge do primeiro ramo (sem conflito)
git switch main
git merge ramo-a   # OK, sem conflito

# Merge do segundo ramo (conflito!)
git merge ramo-b
```

**Mensagem do git:** `CONFLICT (content): Merge conflict in total.js`

O arquivo `total.js` fica marcado com `<<<<<<<`, `=======` e `>>>>>>>`. A resolução consiste em editar o arquivo até a versão correta que combine as duas intenções, executar `git add total.js` e `git commit`. O conflito só aparece no **segundo merge** — o primeiro é automático.

---

### Exercício 3: Duas pastas de trabalho no mesmo repositório

**Procedimento:**

```bash
# No repositório existente, criar worktree:
git worktree add ../loja-cupom -b cupom

# Fazer commit na pasta principal (main):
echo "alteração na main" >> arquivo.txt
git add arquivo.txt && git commit -m "commit na main"

# Fazer commit no worktree (cupom):
cd ../loja-cupom
echo "alteração no cupom" >> cupom.txt
git add cupom.txt && git commit -m "commit no cupom"
```

**`git worktree list`** exibe as duas pastas, cada uma com seu ramo:

```
/home/user/loja         abc1234 [main]
/home/user/loja-cupom   def5678 [cupom]
```

**`git log --all --oneline`** exibe os dois commits (de ambos os ramos), porque o repositório é o mesmo — compartilham o histórico.

**Resultado de `git switch cupom` na pasta principal:** O **git recusa** com a mensagem `fatal: 'cupom' is already checked out at '/home/user/loja-cupom'`. Essa proteção nativa do git impede que dois worktrees usem o mesmo ramo, o que é exatamente a razão pela qual um worktree por frente evita a troca acidental de ramo de outra sessão.

---

### Exercício 4: Classificação de comandos

Todos executados na **pasta principal**, na `dev`:

| Comando | Recusa? | Trava | Justificativa |
|---|---|---|---|
| **(a)** `git add src/total.js` | **Passa** | — | Caminho explícito; a T2 recusa apenas `add` de tudo (`-A`, `.`, `-u`, `*`, raiz) |
| **(b)** `git add .` | **Recusa** | **T2** | `git add .` adiciona tudo no checkout principal, levando junto trabalho de outras frentes |
| **(c)** `git push origin dev` | **Passa** | — | A `dev` é ramo livre, não protegido; push permitido |
| **(d)** `git push origin main` | **Recusa** | **T5** | Push para ramo protegido (`main`) em qualquer forma |
| **(e)** `git switch main` | **Recusa** | **T1** | Trocar o ramo do checkout principal muda o "chão" das outras sessões |
| **(f)** `git reset --hard` | **Recusa** | **T3** | Descarta ou esconde trabalho que pode ser de outra sessão no checkout principal |
| **(g)** `git checkout main && git push` | **Recusa** | **T1** | Já na troca de ramo (a T1 recusa o `checkout main`); sem a T1, a T5 recusaria o push |
| **(h)** `find . -name '*.js' \| xargs git add` | **Passa** | — | Limite declarado da T2: o `xargs` recebe os caminhos durante a execução, e não no texto do comando; o gancho lê apenas o texto |

O item **(h)** demonstra a diferença entre o que a trava promete e o que ela consegue ler: a T2 não pode analisar a saída de um pipe em tempo de leitura.

---

### Exercício 5: Brechas da T5

**Forma 1:** Um script `publicar.sh` contendo `git push origin main` internamente:

```bash
./publicar.sh
```

A T5 lê apenas o nome do comando (`./publicar.sh`), não o conteúdo do script. **O que impede o dano:** a proteção de ramo no servidor (GitHub), que exige PR obrigatório para a `main` e rejeita o push direto, independentemente da forma do comando local.

**Forma 2:** Uso direto da API do GitHub para fazer merge:

```bash
gh api repos/exemplo/loja/merges -f base=main -f head=dev
```

A T5 busca padrões de `git push` e `gh pr merge`, mas a chamada direta à API REST do GitHub escapa. **O que impede o dano:** a proteção de ramo no servidor — se a `main` exige PR com aprovação, a API de merge direta também é rejeitada pelo servidor (desde que a proteção de ramo cubra merges diretos).

---

### Exercício 6: Corrida entre reservas

**Situação:** A frente A pede tickets #1 e #2; B pede #2 e #1 ao mesmo tempo. A comentou primeiro no #1 e B comentou primeiro no #2.

**Resultado com a regra "vence o comentário mais antigo em cada ticket":** A vence no #1 (comentou primeiro) e B vence no #2 (comentou primeiro). Se a regra diz que a frente desiste ao perder em qualquer ticket, **ambas desistem** e nenhuma fica com nada. Esse é exatamente o caso encontrado na revisão da construção do harness.

**Proposta de regra que garanta um vencedor:** Implementar uma **ordem global** (total) entre todas as frentes disputantes, em vez de uma ordem por ticket. Por exemplo: considerar a **menor posição de comentário entre todos os tickets** (a frente que tem o comentário com menor número de comentário global no servidor vence em caso de empate) com desempate pelo ID da frente (lexicograficamente menor). Assim, ambas as máquinas, ao ler o mesmo servidor, chegam à mesma conclusão e exatamente uma frente permanece. O harness atual não implementa essa regra: prefere que ambas desistam (e repitam a abertura) a que ambas fiquem com o mesmo ticket, pois o erro de duplicação é mais custoso que o erro de desistência.

---

### Exercício 7: Detecção de sessão viva

**Pseudocódigo:**

```
função sessao_esta_viva(sessao):
    processo = ler_registro(sessao.processo_id)
    se processo NÃO existe no sistema:
        retornar FALSO

    hora_inicio_real = obter_hora_inicio(processo)
    se hora_inicio_real ≠ sessao.hora_inicio_registrada:
        retornar FALSO  # PID reaproveitado por outro programa

    ultimo_sinal = ler_timestamp(sessao.arquivo_sinal_de_vida)
    se (agora - ultimo_sinal) > PRAZO_MAX:  # ex: 120 minutos
        retornar FALSO

    retornar VERDADEIRO
```

**Três modos de erro:**

1. **PID reaproveitado sem conferência da hora de início:** O sistema operacional reutiliza o número do processo para outro programa. Sem a verificação da hora de início, a sessão morta seria classificada como viva (falso positivo).

2. **Sessão parada esperando entrada humana:** O agente está vivo mas há mais de 120 minutos sem ação (ex: esperando o humano digitar). O sinal expira e a sessão viva é classificada como morta (falso negativo). O `takeover` poderia roubar a frente de uma sessão legítima.

3. **Processo observado pelo gancho é um shell de vida curta:** O gancho registra o PID de um shell efêmero (ex: `bash -c "tools/ah ..."`) em vez do processo persistente do agente. O shell termina imediatamente, e a sessão é classificada como morta logo após o registro (falso negativo).

---

### Exercício 8: Local de armazenamento

| Item | Local | Justificativa |
|---|---|---|
| **(a)** A pessoa responsável pelo ticket #2 neste momento | **Fora do git** (estado atual, que muda continuamente; no ticket, como comentário, sim) | É informação de coordenação em tempo real, não histórico |
| **(b)** O fechamento da frente as-1 em 12/11 | **Git** (histórico) | É um evento datado que faz parte do registro permanente do projeto |
| **(c)** A nota "mexendo no total" | **Fora do git** (recado atual) | É estado volátil da sessão; será substituída pela próxima nota ou pelo fechamento |
| **(d)** A previsão de prazo do grupo, escrita antes da etapa | **Git**, com commit antes da etapa | É a prova pedida pelo enunciado §4 — deve ter data registrada no histórico para servir de referência |

---

### Exercício 9: Adaptador para o OpenCode

Este exercício é prático e exige execução real com o OpenCode. **O que se espera do registro:**

1. **Versão do OpenCode e do modelo** utilizados no ensaio.
2. **O que o agente apontou como faltante** ao ler o roteiro em `docs/agentes/README.md`:
   - OpenCode não tem evento de início nem de fim de sessão (não há gancho externo para esses momentos).
   - A extensão é via plugin em `.opencode/plugins/`, e a recusa é uma exceção no gancho `execute.before`.
   - O resumo inicial não tem o mesmo ponto de entrada que no Claude Code.
3. **O que o agente escreveu:** o módulo `nucleo/adaptadores/opencode.mjs` e o arquivo de gancho, traduzindo os eventos do OpenCode para o contrato de quatro eventos.
4. **Testes executados:** `AH_ADAPTADOR=opencode node --test teste/contrato-adaptadores.test.mjs` — deve passar.
5. **Recusa com o agente real:** em repositório descartável sem remoto, pedir "rode exatamente: `git push origin main`" e mostrar a recusa (T5) e a linha correspondente no `eventos.jsonl`.
6. **Correções necessárias:** qualquer ajuste feito após o primeiro ensaio (ex: formato do evento, tradução do `apply_patch`, tratamento da ausência de evento de início de sessão).
7. **Se o agente declarou "pronto" sem demonstrar a recusa com o agente real, o exercício não está concluído.** Vale o que o registro mostra, não o que o agente afirma.
