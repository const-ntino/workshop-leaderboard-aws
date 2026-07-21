# Conceitos

Tudo que você precisa entender pra montar seu placar. Sem enrolação e
na ordem em que as coisas aparecem no workshop.

---

## 1. Por que um jogo precisa de backend pra ter placar

Seu jogo roda na máquina de quem joga. Se você guardar o recorde num
arquivo local, cada jogador tem o próprio recorde e ninguém vê o do
outro. Placar global exige um lugar neutro na internet que todo mundo
consegue ler e escrever.

Esse "lugar neutro" é o backend. Historicamente isso significava alugar
um servidor: uma máquina ligada 24 horas, que você configura, atualiza
e paga por hora mesmo quando ninguém joga.

Pra jam isso é péssimo. Você vai ter tráfego por três dias e zero
depois. Pagar máquina ligada o mês inteiro pra isso não faz sentido.

---

## 2. Serverless

Serverless não quer dizer "sem servidor". Quer dizer que o servidor
não é problema seu. Você entrega o código, a AWS roda quando alguém
chama, e cobra por execução.

O que muda na prática:

| Servidor tradicional | Serverless |
|---|---|
| paga por hora ligada | paga por requisição |
| você atualiza o sistema | AWS cuida |
| escala você configura | escala sozinho |
| ninguém jogando = ainda paga | ninguém jogando = zero |

Esse último ponto é o que importa pra jam. Seu placar pode ficar no ar
por meses sem custo enquanto ninguém joga.

---

## 3. As três peças

```
   seu jogo  ──POST/GET──▶  API Gateway  ──▶  Lambda  ──▶  DynamoDB
  (qualquer                  (a porta)      (o cérebro)   (a memória)
    engine)
```

**API Gateway** é a porta de entrada. Ele te dá uma URL pública HTTPS
e encaminha o que chega pro seu código. É o único endereço que o seu
jogo precisa conhecer.

**Lambda** é o seu código. Uma função que roda quando alguém bate na
porta, faz o que tem que fazer, e some. Não fica ligada esperando.
No nosso caso ela valida o score e grava.

**DynamoDB** é o banco de dados. Guarda os scores e devolve o top 10
quando pedido.

---

## 4. HTTP: a língua franca

O motivo de esse workshop funcionar em qualquer engine é que a
comunicação é HTTP puro, e toda engine sabe fazer HTTP.

**Métodos** dizem a intenção:
- `POST` mando um dado novo (registrar score)
- `GET` peço um dado (ler o top 10)
- `DELETE` apago (resetar o placar)

**JSON** é o formato do dado. Texto estruturado que todo mundo lê:

```json
{"player": "Ana", "score": 150}
```

**Headers** são metadados da requisição. É onde vai o token:

```
Content-Type: application/json
X-Team-Token: seu-token-secreto
```

**Status codes** são a resposta resumida em número:

| Código | Significa |
|---|---|
| 200 | deu certo |
| 201 | deu certo e criei algo |
| 400 | você mandou errado |
| 401 | você não tem permissão |
| 404 | esse endereço não existe |
| 500 | eu quebrei aqui do meu lado |

Decorar essa tabela resolve 90% do debug de API.

---

## 5. Infraestrutura como código

Você poderia criar tudo clicando no console da AWS. O problema: daqui
a uma semana você não lembra o que clicou, não consegue repetir, e não
consegue apagar tudo de uma vez.

Em vez disso, você descreve o que quer num arquivo (`template.yaml`) e
manda a AWS construir. Isso se chama infraestrutura como código.

- **CloudFormation** é o serviço da AWS que lê essa descrição e cria
  os recursos.
- **SAM** (Serverless Application Model) é uma camada em cima do
  CloudFormation que encurta muito a escrita pra serverless. O que
  seriam 200 linhas viram 30.
- **Stack** é o conjunto de recursos criado a partir de um template.
  Apagar a stack apaga tudo junto, sem sobrar lixo pagando.

Trecho do nosso template, comentado:

```yaml
PlacarTable:
  Type: AWS::DynamoDB::Table
  Properties:
    BillingMode: PAY_PER_REQUEST   # paga por requisição, não por capacidade reservada
    KeySchema:
      - AttributeName: pk          # chave de partição
        KeyType: HASH
      - AttributeName: sk          # chave de ordenação
        KeyType: RANGE
```

---

## 6. Como o DynamoDB guarda o placar

DynamoDB não é SQL. Não tem `JOIN`, não tem `ORDER BY` livre. Você
precisa desenhar a chave pensando em como vai ler.

Cada item tem duas partes na chave:
- **pk** (partition key): agrupa os itens
- **sk** (sort key): ordena dentro do grupo

No nosso placar:

| pk | sk | player | score |
|---|---|---|---|
| SCORE | `000000000150#a3f2` | Ana | 150 |
| SCORE | `000000000087#b1c9` | Bruno | 87 |

O truque está no `sk`. O score vira texto com zeros à esquerda
(`150` → `000000000150`). Texto ordena alfabeticamente, e com o
zero-padding a ordem alfabética passa a ser igual à ordem numérica.
Aí basta ler ao contrário:

```python
res = table.query(
    KeyConditionExpression=Key("pk").eq("SCORE"),
    ScanIndexForward=False,   # ordem decrescente
    Limit=10,                 # só os 10 primeiros
)
```

Sem o padding, `"87"` viria depois de `"150"` na ordem alfabética,
porque `"8"` é maior que `"1"`.

O `#a3f2` no final é um pedaço aleatório. Serve pra dois jogadores com
o mesmo score não sobrescreverem um ao outro.

As estatísticas de sessão usam a mesma tabela com outra pk:

| pk | sk | contagem |
|---|---|---|
| STATS | `death#pista_2` | 39 |

---

## 7. Nunca confie no cliente

Seu jogo roda na máquina do jogador. Isso significa que o jogador pode
modificar o jogo, ler o que tem dentro dele, e chamar sua API
diretamente sem passar pelo jogo:

```bash
curl -X POST "$API/scores" \
  -H "Content-Type: application/json" \
  -H "X-Team-Token: seu-token" \
  -d '{"player":"Hacker","score":999999999}'
```

Por isso toda validação mora no Lambda, nunca no jogo:

```python
if not isinstance(score, int) or isinstance(score, bool):
    return _bad("score deve ser inteiro")
if score < 0 or score > MAX_SCORE:
    return _bad("score fora da faixa permitida")
```

**Sobre o token, com honestidade:** ele está dentro do seu jogo, então
quem se dispuser a procurar acha. O token não é segurança forte, é
fricção. Ele impede o curioso casual, não o determinado. Pra jam isso
basta. Pra jogo comercial você precisaria de autenticação de verdade,
com credencial gerada por jogador.

O que realmente protege num contexto de jam:
- **faixa de valores**: score impossível é rejeitado
- **throttle**: 10 requisições por segundo por padrão, então curl em
  loop bate na parede
- **tamanho do payload**: corpo gigante é recusado antes de processar

---

## 8. Assíncrono, e por que isso não é opcional

Rede é lenta e falha. Se o seu jogo parar pra esperar a resposta do
servidor, ele congela na frente do jogador. Jogo que trava esperando
API perde nota na avaliação.

A regra: **dispara e esquece**. Você manda a requisição, o jogo segue
rodando, e quando a resposta chegar você trata.

```gdscript
# Godot: HTTPRequest é assíncrono por natureza
http.request_completed.connect(_ao_responder)
http.request(API + "/scores", headers, HTTPClient.METHOD_POST, corpo)
# o jogo continua rodando daqui
```

A segunda regra: **falhou, guarda e reenvia**. Se a rede caiu na hora
do envio, o score vai pra uma fila em memória e sobe quando a conexão
voltar:

```gdscript
if err != OK:
    _fila_offline.append({"player": player, "score": score})
```

---

## 9. Quanto isso custa de verdade

**Contas criadas a partir de 15/07/2025** entram no Free Plan: US$ 100
em créditos ao criar a conta, mais até US$ 100 completando tarefas de
onboarding. O plano dura 6 meses ou até os créditos acabarem, o que
vier primeiro. Quando acaba, a conta é **pausada automaticamente** e o
cartão não é cobrado.

**Contas antigas** seguem no modelo anterior de 12 meses, ou já estão
no pago.

**Cotas sempre gratuitas** (valem pra sempre, não só no começo):
- Lambda: 1 milhão de invocações por mês
- DynamoDB: 25 GB de armazenamento

Uma jam inteira não chega perto desses números. Se 200 pessoas jogarem
seu jogo 10 vezes cada, são 2 mil requisições. A cota é de um milhão.

**A ressalva honesta:** o API Gateway não está na lista de sempre
gratuito. HTTP API custa por volta de US$ 1 por milhão de requisições.
Alguns milhares de requisições numa jam dão frações de centavo, mas
não é tecnicamente zero.

**Por isso o alarme de budget existe.** É o cinto de segurança:
configura pra avisar se passar de US$ 5 e você dorme tranquilo.
