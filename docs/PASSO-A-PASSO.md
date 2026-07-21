# Passo a passo

Do zero ao placar funcionando. Cada passo tem um teste no fim: se o
teste passar, segue. Se não passar, abre o `SOCORRO.md`.

Tudo aqui usa só ferramenta gratuita e de código aberto.

---

## Checkpoint 0 — Antes de tudo

```bash
git clone https://github.com/SEU-USUARIO/placar-global.git
cd placar-global
```

### Teste sem conta AWS (funciona em qualquer máquina)

Antes de mexer com nuvem, dá pra rodar a suíte de testes do backend
localmente. Os testes usam um DynamoDB falso em memória:

```bash
pip install boto3 moto pytest --break-system-packages
cd backend
python -m pytest tests/ -v
```

Esperado: **12 testes passando**. Isso prova que o código do placar
funciona antes de você gastar um minuto com AWS.

---

## Checkpoint 1 — Backend no ar

### 1.1 Conta AWS

Se ainda não tem: crie em `aws.amazon.com`. Precisa de cartão de
crédito mesmo no plano gratuito (é verificação de identidade).

Escolha o **Free Plan** se for conta nova. Ele pausa sozinho quando os
créditos acabam, em vez de cobrar o cartão.

### 1.2 Credencial de acesso

Você precisa de uma chave pra CLI usar. No console:

1. Busque por **IAM**
2. **Users** → **Create user**
3. Nome: `workshop-cli`
4. Em permissões, escolha **Attach policies directly** → marque
   **AdministratorAccess**
5. Depois de criar, entre no usuário → aba **Security credentials** →
   **Create access key** → escolha **Command Line Interface (CLI)**
6. Guarde a **Access key ID** e a **Secret access key**

> A Secret aparece uma vez só. Se perder, apague a chave e crie outra.

> Nota de segurança: `AdministratorAccess` é permissão total. Pro
> workshop resolve rápido, mas em projeto de verdade você daria só o
> que a aplicação precisa.

### 1.3 Instalar AWS CLI

- **Windows**: baixe o instalador MSI em `aws.amazon.com/cli`
- **macOS**: `brew install awscli`
- **Linux**: `sudo apt install awscli` ou o instalador oficial

Teste:
```bash
aws --version
```

### 1.4 Configurar a CLI

```bash
aws configure
```

Ele pergunta quatro coisas:

| Pergunta | O que responder |
|---|---|
| AWS Access Key ID | a chave do passo 1.2 |
| AWS Secret Access Key | a secret do passo 1.2 |
| Default region name | `us-east-1` |
| Default output format | `json` |

> **A região importa muito.** Se você deixar em branco, seus recursos
> podem ir parar em outro lugar e você não acha depois. Use
> `us-east-1` pra todo mundo ficar igual.

Teste:
```bash
aws sts get-caller-identity
```

Esperado: um JSON com o número da sua conta. Se der erro de
credencial, volte ao 1.4.

### 1.5 Instalar SAM CLI

- **Windows**: instalador MSI em
  `docs.aws.amazon.com/serverless-application-model` (procure por
  "Install the AWS SAM CLI")
- **macOS**: `brew install aws-sam-cli`
- **Linux**: instalador oficial `.zip`

Teste:
```bash
sam --version
```

### 1.6 Gerar seu token

Cada equipe precisa do próprio token. Ele autoriza a escrita no seu
placar.

**Linux / macOS / Git Bash:**
```bash
openssl rand -hex 16
```

**Windows PowerShell:**
```powershell
-join ((1..32) | ForEach-Object { '{0:x}' -f (Get-Random -Max 16) })
```

**Qualquer lugar com Python:**
```bash
python -c "import secrets; print(secrets.token_hex(16))"
```

Copie o resultado. Você vai usar ele duas vezes: no deploy e no jogo.

### 1.7 Deploy

```bash
cd backend
sam build
sam deploy --guided
```

O `--guided` faz perguntas. Responda assim:

| Pergunta | Resposta |
|---|---|
| Stack Name | `placar-jam` |
| AWS Region | `us-east-1` |
| Parameter TeamToken | cole o token do passo 1.6 |
| Parameter MaxScore | Enter (aceita 1000000) |
| Confirm changes before deploy | `n` |
| Allow SAM CLI IAM role creation | `Y` |
| Disable rollback | `n` |
| Save arguments to configuration file | `Y` |

O deploy leva de 2 a 4 minutos. No fim ele imprime a saída `ApiUrl`.
**Anote essa URL.**

### 1.8 Testar o backend

Guarde os dois valores em variáveis pra não ficar repetindo:

**Linux / macOS / Git Bash:**
```bash
export API="https://SEU-ID.execute-api.us-east-1.amazonaws.com"
export TOKEN="seu-token"

curl -s -X POST "$API/scores" \
  -H "Content-Type: application/json" \
  -H "X-Team-Token: $TOKEN" \
  -d '{"player":"Teste","score":150}'

curl -s "$API/scores?limit=10"
```

**Windows PowerShell** (atenção: `curl` no PowerShell é um apelido pra
outro comando e se comporta diferente — use `curl.exe`):
```powershell
$API = "https://SEU-ID.execute-api.us-east-1.amazonaws.com"
$TOKEN = "seu-token"

curl.exe -s -X POST "$API/scores" `
  -H "Content-Type: application/json" `
  -H "X-Team-Token: $TOKEN" `
  -d '{\"player\":\"Teste\",\"score\":150}'

curl.exe -s "$API/scores?limit=10"
```

Esperado no POST: `{"ok": true, "player": "Teste", "score": 150}`
Esperado no GET: um JSON com o `top` contendo o Teste.

Também dá pra abrir a URL do GET direto no navegador, é uma leitura
pública.

### 1.9 Alarme de budget (não pule)

```bash
aws budgets create-budget \
  --account-id $(aws sts get-caller-identity --query Account --output text) \
  --budget '{"BudgetName":"placar-jam","BudgetLimit":{"Amount":"5","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers '[{"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"SEU@EMAIL"}]}]'
```

Troque `SEU@EMAIL` pelo seu e-mail. Isso avisa se o gasto passar de
US$ 4 (80% de 5).

---

## Checkpoint 2 — O jogo fala com o placar

Abra o snippet da sua engine na pasta `snippets/` e troque as duas
primeiras linhas pela sua URL e seu token.

### Godot 4

1. Copie `snippets/godot4.gd` pra raiz do seu projeto como `placar.gd`
2. Troque `API` e `TOKEN` no topo do arquivo
3. Registre como autoload: **Project → Project Settings → Autoload**,
   aponte pro `placar.gd`, nome `Placar`
4. Onde o jogo termina, chame:
   ```gdscript
   Placar.enviar_score(nome_do_jogador, score_atual)
   ```
5. Na tela de game over, pra mostrar o ranking:
   ```gdscript
   Placar.buscar_top10(func(top):
       for i in range(top.size()):
           print("%d. %s - %d" % [i+1, top[i].player, top[i].score])
   )
   ```

### Unity

1. Copie `snippets/unity.cs` pro seu projeto
2. Troque `API` e `TOKEN`
3. Anexe o script num GameObject que não é destruído entre cenas
4. Chame `EnviarScore(nome, score)` no game over

### GameMaker

1. Copie o conteúdo de `snippets/gamemaker.gml` pra um script
2. Troque as macros `PLACAR_API` e `PLACAR_TOKEN`
3. Crie um objeto persistente com o evento **Async - HTTP** conforme o
   comentário no arquivo
4. Chame `placar_enviar_score(nome, score)` no game over

### Web / HTML5

1. Copie `snippets/web.js` pro seu projeto
2. Troque `API` e `TOKEN`
3. `import { enviarScore, buscarTop10 } from './web.js'`

### As duas regras que valem pra todas

1. **A chamada nunca bloqueia o jogo.** Todos os snippets já são
   assíncronos. Não tente "esperar" a resposta.
2. **Falhou, guarda e reenvia.** Todos já implementam a fila offline.
   Chame `reenviar_pendentes()` no começo de cada partida.

### Teste

Jogue, morra, e confira se o score apareceu:
```bash
curl -s "$API/scores?limit=10"
```

---

## Checkpoint 3 — Tente quebrar seu próprio placar

Rode os três ataques contra a sua API:

```bash
# 1. score impossível
curl -s -X POST "$API/scores" -H "Content-Type: application/json" \
  -H "X-Team-Token: $TOKEN" -d '{"player":"Hacker","score":99999999999}'
# esperado: 400, fora da faixa permitida

# 2. sem token
curl -s -X POST "$API/scores" -H "Content-Type: application/json" \
  -d '{"player":"Hacker","score":100}'
# esperado: 401

# 3. nome com script
curl -s -X POST "$API/scores" -H "Content-Type: application/json" \
  -H "X-Team-Token: $TOKEN" -d '{"player":"<script>alert(1)</script>","score":10}'
# esperado: 400, nome inválido
```

Abra `backend/src/app.py` e procure a função `post_score`. Toda a
validação está lá, do lado do servidor. É esse o ponto: o jogo pode
mentir, o Lambda não acredita.

Pra ajustar o teto de score pro seu jogo:
```bash
sam deploy --parameter-overrides MaxScore=50000
```

---

## Checkpoint 4 — Descubra onde o jogador desiste

Registre eventos ao longo da partida:

```gdscript
Placar.registrar_evento("start")
Placar.registrar_evento("death", "pista_2")
Placar.registrar_evento("finish")
```

Depois leia o resumo:
```bash
curl -s "$API/stats"
```

Resposta:
```json
{"stats": {"start": 87, "death#pista_2": 39, "finish": 9}}
```

Os eventos aceitos são `start`, `death`, `quit`, `finish` e
`checkpoint`. O segundo parâmetro (`detail`) é livre: use pro que fizer
sentido no seu jogo (número da fase, nome da sala, tipo de inimigo).

---

## Resetar o placar

Antes de abrir o jogo pro público, limpe os dados de teste:

```bash
curl -s -X DELETE "$API/scores" -H "X-Team-Token: $TOKEN"
```

Isso apaga só os scores. Pra apagar também as estatísticas:
```bash
curl -s -X DELETE "$API/scores?stats=true" -H "X-Team-Token: $TOKEN"
```

---

## Publicar no itch.io

1. Na engine, exporte pra **Web / HTML5**
2. Teste local antes de subir (abrir o arquivo direto no navegador não
   funciona, precisa servir por HTTP):
   ```bash
   cd pasta-do-export
   python -m http.server 8000
   ```
   Abra `http://localhost:8000`
3. No itch.io: **Upload new project** → tipo **HTML**
4. Compacte os arquivos exportados (os arquivos, não a pasta que os
   contém) e suba o zip
5. Marque a opção **This file will be played in the browser** no
   arquivo principal
6. Configure largura e altura iguais à resolução do seu jogo
7. Deixe a página pública

O placar funciona de dentro do iframe do itch.io sem ajuste nenhum: a
API já responde com CORS liberado.

---

## Apagar tudo quando acabar

```bash
sam delete --stack-name placar-jam
```

Isso remove a API, a função e a tabela de uma vez. Nada fica pra trás
consumindo crédito.
