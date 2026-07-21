# Antes do workshop

Faça isso **de casa**, com sua internet. A rede do local pode bloquear
downloads e até o console da AWS, e você não quer descobrir isso na
hora.

Leva uns 20 minutos. Tudo aqui é gratuito.

---

## Obrigatório

### 1. Clonar o repositório

```bash
git clone https://github.com/SEU-USUARIO/placar-global.git
```

Se não tem git: `git-scm.com`

### 2. Python 3

Teste:
```bash
python --version
```
Precisa ser 3.9 ou maior. Se não tiver: `python.org`

### 3. Rodar os testes (prova que está tudo certo)

```bash
pip install boto3 moto pytest --break-system-packages
cd placar-global/backend
python -m pytest tests/ -v
```

Se aparecerem **12 testes passando**, você está pronto pra metade do
workshop mesmo sem conta AWS.

---

## Pra acompanhar o hands-on completo

Precisa de conta AWS. Sem ela você ainda aproveita bem o workshop
(veja a última seção), mas não vai subir seu próprio backend.

### 4. Conta AWS

Crie em `aws.amazon.com`. Precisa de cartão de crédito, mesmo no plano
gratuito, porque é verificação de identidade.

Se for conta nova, escolha o **Free Plan**: quando os créditos acabam,
a conta é pausada em vez de cobrar o cartão.

### 5. Chave de acesso

No console da AWS:
1. Busque **IAM** → **Users** → **Create user**
2. Nome: `workshop-cli`
3. **Attach policies directly** → marque **AdministratorAccess**
4. Depois de criado, abra o usuário → **Security credentials** →
   **Create access key** → **Command Line Interface (CLI)**
5. Guarde a **Access key ID** e a **Secret access key** num lugar
   seguro. A secret aparece uma vez só.

### 6. AWS CLI

- Windows: instalador MSI em `aws.amazon.com/cli`
- macOS: `brew install awscli`
- Linux: `sudo apt install awscli`

Configure:
```bash
aws configure
```
- Access Key ID: a do passo 5
- Secret Access Key: a do passo 5
- Default region: `us-east-1`
- Default output: `json`

Teste:
```bash
aws sts get-caller-identity
```
Tem que devolver um JSON com o número da sua conta.

### 7. SAM CLI

É uma instalação separada da AWS CLI.

- Windows: instalador MSI (busque "Install AWS SAM CLI" na doc da AWS)
- macOS: `brew install aws-sam-cli`
- Linux: instalador oficial `.zip`

Teste:
```bash
sam --version
```

---

## Checklist final

Antes de sair de casa, esses quatro comandos precisam responder sem
erro:

```bash
git --version
python --version
aws sts get-caller-identity
sam --version
```

---

## Não vou ter conta AWS, ainda vale a pena ir?

Vale. Você vai:
- entender a arquitetura inteira e sair sabendo montar depois
- rodar os testes do backend na sua máquina (não precisa de conta)
- integrar o placar no **seu** jogo usando o endpoint compartilhado da
  jam, com um token de equipe que eu forneço na hora
- levar o repositório completo pra subir o seu quando quiser

Ou seja: você sai do workshop com placar funcionando no seu jogo. O
que fica pra depois é só ter o backend na sua própria conta.

---

## Traga também

- Seu jogo, se já tiver algo rodando (qualquer engine)
- Carregador
- Se puder, um plano de dados no celular pra usar como rede reserva
