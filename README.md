# Placar Global com AWS

Material da oficina da game jam. Em duas horas, seu jogo ganha um
leaderboard online que funciona em qualquer engine e continua no ar
depois do evento.

Tudo aqui usa ferramenta gratuita e de código aberto.

---

## Comece por aqui

1. **[PRE-REQUISITOS.md](PRE-REQUISITOS.md)** — o que instalar antes
   (faça de casa)
2. **[docs/PASSO-A-PASSO.md](docs/PASSO-A-PASSO.md)** — o guia do
   workshop, do zero ao placar no ar
3. **[docs/CONCEITOS.md](docs/CONCEITOS.md)** — o porquê de cada peça
4. **[docs/SOCORRO.md](docs/SOCORRO.md)** — quando der erro

---

## O que tem aqui

```
backend/
  template.yaml     infra: DynamoDB + Lambda + API Gateway
  src/app.py        as rotas, a validação, o contador de sessões
  tests/            12 testes, rodam sem conta AWS
snippets/
  godot4.gd         Godot 4 (GDScript)
  unity.cs          Unity (UnityWebRequest)
  gamemaker.gml     GameMaker (Async HTTP)
  web.js            jogo web / build HTML5
docs/               conceitos, passo a passo, socorro
```

---

## O que o placar faz

| Rota | O que faz |
|---|---|
| `POST /scores` | registra um score |
| `GET /scores?limit=10` | devolve o top N |
| `DELETE /scores` | reseta o placar |
| `POST /sessions` | registra um evento (morte, desistência, fim) |
| `GET /stats` | resumo dos eventos |

Escrita exige o header `X-Team-Token`. Leitura é pública, então dá pra
abrir o `GET /scores` direto no navegador.

---

## Testar sem conta AWS

```bash
pip install boto3 moto pytest --break-system-packages
cd backend && python -m pytest tests/ -v
```

12 testes usando um DynamoDB falso em memória. Prova que o código
funciona antes de tocar na nuvem.

---

## Subir o seu

```bash
cd backend
sam build
sam deploy --guided
```

Passo a passo completo, com todas as respostas do `--guided`, em
[docs/PASSO-A-PASSO.md](docs/PASSO-A-PASSO.md).

---

## Checkpoints

Se você se perder durante o workshop, cada etapa tem uma tag:

```bash
git stash              # guarda o que você mexeu
git checkout checkpoint-2
```

| Tag | Estado |
|---|---|
| `checkpoint-1` | backend pronto pra deploy |
| `checkpoint-2` | snippets das engines |
| `checkpoint-3` | validação anti-trapaça |
| `checkpoint-4` | contador de sessões |

A branch `main` sempre tem a versão completa. Pra voltar pra ela:

```bash
git checkout main
```

---

## As duas regras de ouro

1. **A chamada nunca bloqueia o jogo.** Jogo que congela esperando a
   API perde nota na avaliação.
2. **Falhou, guarda e reenvia.** Todos os snippets já têm fila
   offline.

---

## Custo

Lambda e DynamoDB têm cota mensal gratuita que uma jam inteira não
chega perto (1 milhão de invocações e 25 GB). API Gateway custa por
volta de US$ 1 por milhão de requisições, o que dá frações de centavo
na escala de uma jam.

Mesmo assim, configure o alarme de budget do passo 1.9 do passo a
passo. É o cinto de segurança.

Quando acabar, apague tudo:
```bash
sam delete --stack-name placar-jam
```
