# FAQ

Erros que aparecem de verdade, na ordem em que costumam aparecer.
Procure pela mensagem que você viu.

\---

## Instalação e credencial

### `aws: command not found` / `'aws' não é reconhecido`

A CLI não está instalada, ou o terminal foi aberto antes da
instalação. Feche e abra o terminal de novo. Se persistir, reinstale.

### `Unable to locate credentials`

Você não rodou `aws configure`, ou rodou em outro usuário do sistema.

```bash
aws configure
aws sts get-caller-identity
```

### `The security token included in the request is invalid`

A Access Key foi apagada, desativada, ou você copiou com espaço no
começo/fim. Gere uma nova no IAM e rode `aws configure` de novo.

### `ExpiredToken`

Credencial temporária venceu. Comum quando se usa SSO ou credencial de
laboratório. Renove a sessão.

### `sam: command not found`

SAM CLI não instalada. Ela é separada da AWS CLI, são duas instalações
diferentes.

\---

## Deploy

### `User ... is not authorized to perform: cloudformation:CreateStack`

O usuário IAM não tem permissão suficiente. Anexe a policy
`AdministratorAccess` no usuário (IAM → Users → seu usuário →
Add permissions).

### `Stack ... is in ROLLBACK\_COMPLETE state and can not be updated`

Um deploy anterior falhou e deixou a stack num estado morto. Apague
antes de tentar de novo:

```bash
aws cloudformation delete-stack --stack-name placar-jam
# espere uns 30 segundos e rode o deploy novamente
```

### `Requires capabilities: \[CAPABILITY\_IAM]`

Você respondeu `N` na pergunta sobre criar IAM role. Rode
`sam deploy --guided` de novo e responda `Y` nessa pergunta.

### O deploy funcionou mas eu não acho os recursos no console

Quase sempre é região errada. Confira o canto superior direito do
console: precisa estar em **US East (N. Virginia)** se você usou
`us-east-1`.

Pra confirmar onde a stack foi parar:

```bash
aws cloudformation describe-stacks --stack-name placar-jam --region us-east-1
```

### Criei a stack na região errada

Apague e refaça na certa:

```bash
aws cloudformation delete-stack --stack-name placar-jam --region REGIAO-ERRADA
cd backend \&\& sam deploy --region us-east-1 --stack-name placar-jam
```

### `Error: Unable to upload artifact ... referenced by CodeUri`

Você rodou `sam deploy` sem rodar `sam build` antes. Rode os dois na
ordem.

\---

## Chamando a API

### No PowerShell, o `curl` se comporta estranho

No Windows PowerShell, `curl` é um apelido pro `Invoke-WebRequest`, que
tem sintaxe diferente. Use `curl.exe` explicitamente:

```powershell
curl.exe -s -X POST "$API/scores" -H "Content-Type: application/json" -H "X-Team-Token: $TOKEN" -d '{\\"player\\":\\"Teste\\",\\"score\\":150}'
```

Repare também que as aspas dentro do JSON precisam de barra invertida
no PowerShell.

### `{"message":"Not Found"}`

A URL está com caminho errado. Confira:

* a URL base termina **sem** barra no final
* o caminho é `/scores`, `/sessions` ou `/stats`

Certo: `https://abc123.execute-api.us-east-1.amazonaws.com/scores`
Errado: `https://abc123.execute-api.us-east-1.amazonaws.com//scores`

### `401` no POST

Token ausente ou errado. Confira:

* o header é exatamente `X-Team-Token`
* o valor é o mesmo que você passou no `TeamToken` durante o deploy
* não tem espaço sobrando no começo ou no fim

Se você perdeu o token, redeploy com um novo:

```bash
sam deploy --parameter-overrides TeamToken=novo-token-aqui
```

### `400` com `score deve ser inteiro`

Você mandou o score como texto (`"150"` em vez de `150`) ou como
decimal (`150.5`). A engine pode estar convertendo. Force inteiro
antes de enviar.

### `400` com `nome inválido`

O nome tem caractere fora do permitido, está vazio, ou passa de 24
caracteres. São aceitos letras, números, espaço, hífen e ponto.

### `400` com `payload grande demais`

O corpo passou de 1024 bytes. Você provavelmente está mandando algo a
mais junto (estado do jogo inteiro, por exemplo). Mande só `player` e
`score`.

### `429` ou requisições sendo recusadas

Você bateu no limite de 10 requisições por segundo. Isso é proteção,
não bug. No jogo, não envie score a cada frame.

\---

## No jogo

### O score não aparece no placar, mas o jogo não dá erro

Quase sempre a requisição está falhando em silêncio. Coloque um print
no callback de resposta pra ver o status:

```gdscript
func \_ao\_responder(\_r, code, \_h, body):
    print("status: ", code, " corpo: ", body.get\_string\_from\_utf8())
```

Se o código for 0, a requisição nem saiu (URL malformada ou sem rede).

### O jogo trava por um instante ao enviar o score

Você está esperando a resposta em vez de tratar por callback. Confira
se está usando o snippet como veio, sem transformar em chamada
bloqueante.

### O placar funciona local mas não no itch.io

Confira se você trocou a URL no arquivo antes de exportar. É comum
exportar com a URL de exemplo ainda no código.

### O build web mostra tela preta

Você abriu o `index.html` direto do disco (`file://`). Builds web
precisam ser servidos por HTTP:

```bash
python -m http.server 8000
```

### Erro de CORS no console do navegador

A API já responde com CORS liberado pra qualquer origem. Se está vendo
esse erro, provavelmente a URL está errada e o navegador está tratando
a resposta de erro como bloqueio. Teste a mesma URL no curl.

\---

## Custo e conta

### Como eu sei quanto gastei?

Console → busque por **Billing** → **Bills**. O gasto do mês aparece
por serviço.

### Como eu paro tudo?

```bash
sam delete --stack-name placar-jam
```

Isso apaga a API, a função e a tabela. Sem recurso, sem custo.

### Recebi aviso do alarme de budget

Alguém está chamando sua API muito mais do que o esperado. Opções:

1. Trocar o token (redeploy com `TeamToken` novo) invalida o antigo
2. Apagar a stack de vez com `sam delete`

