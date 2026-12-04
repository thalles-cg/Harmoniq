# HarmoniQ

**Descubra músicas pelos acordes ou pelo áudio.**

O HarmoniQ é um sistema web desenvolvido como Trabalho de Conclusão de Curso (TCC), com o objetivo de facilitar a descoberta de músicas a partir de suas progressões harmônicas ou dos acordes que o usuário conhece.

A aplicação oferece diferentes formas de pesquisa musical, permitindo encontrar músicas mesmo quando o usuário não sabe seu título ou artista. Também disponibiliza reconhecimento de acordes por áudio e recursos para contribuição com o catálogo.

## Funcionalidades

### Busca por progressão harmônica

Permite pesquisar músicas informando uma sequência de acordes. O sistema converte as cifras em graus harmônicos relativos, possibilitando comparar progressões independentemente da tonalidade.

A comparação utiliza a distância de Levenshtein para identificar correspondências, inclusive quando existem diferenças entre as sequências.

### Busca por repertório

Permite informar os acordes conhecidos pelo usuário e encontrar músicas que contenham combinações compatíveis. Os resultados são apresentados conforme o percentual de correspondência entre os acordes informados e aqueles presentes nas músicas.

### Reconhecimento de acordes por áudio

Permite enviar arquivos de áudio ou realizar gravações diretamente pelo navegador. O sistema utiliza o modelo BTC (*Bidirectional Transformer for Chord Recognition*) para identificar os acordes presentes no áudio. A sequência reconhecida pode ser utilizada nas modalidades de busca por progressão harmônica e por repertório.

### Repertório pessoal

Usuários autenticados podem adicionar e remover acordes conhecidos de seu repertório, que pode ser utilizado como base para a busca por músicas.

### Contribuição com o catálogo

Usuários autenticados podem enviar solicitações de inclusão de músicas e acordes. As contribuições passam por um processo de avaliação antes de serem incorporadas ao catálogo.

### Administração

Usuários com permissões administrativas podem consultar, aprovar e rejeitar solicitações de inclusão de músicas e acordes.

## Tecnologias

| Componente | Tecnologias |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS, TanStack Router e TanStack Query |
| Backend | Python, FastAPI, SQLAlchemy e PostgreSQL |
| Migrações do banco | Alembic |
| Reconhecimento de áudio | BTC e ferramentas de processamento de áudio |
| Processamento de áudio | FFmpeg |
| Testes automatizados | pytest |

## Estrutura do repositório

O projeto está organizado em três diretórios principais:

```text
Harmoniq/
├── backend/
│   ├── migrations/
│   │   └── versions/
│   ├── src/
│   │   ├── controller/
│   │   ├── database/
│   │   ├── model/
│   │   ├── router/
│   │   ├── schema/
│   │   └── service/
│   ├── tests/
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
│
├── btc/
│   ├── .venv/              # Criado localmente; não versionado
│   ├── transcrever_audio.py
│   └── ...
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── ...
│
├── .gitignore
├── LICENSE
└── README.md
```

- **`frontend/`**: aplicação web, interfaces de pesquisa, autenticação, perfil, contribuição e administração, além da comunicação com a API.
- **`backend/`**: API, regras de negócio, autenticação, gerenciamento dos dados, buscas musicais e operações do catálogo.
- **`btc/`**: componentes responsáveis pela execução do modelo BTC e pelo processamento dos resultados do reconhecimento de acordes.

## Requisitos

Para executar o projeto localmente, são necessários:

- Python;
- Node.js e npm;
- PostgreSQL;
- FFmpeg;
- Git.

O módulo BTC utiliza dependências Python próprias. Por isso, ele precisa de um ambiente virtual separado daquele utilizado pelo backend.

## Configuração e execução

O frontend, o backend e o módulo BTC são componentes separados. As instruções a seguir consideram o uso do Windows com PowerShell.

### 1. Clonar o repositório

```powershell
git clone https://github.com/thalles-cg/Harmoniq.git
cd Harmoniq
```

### 2. Configurar o banco de dados

O backend utiliza PostgreSQL para armazenar as informações da aplicação. Antes de iniciar o serviço, é necessário criar um banco de dados.

#### 2.1. Criar o banco de dados

Instale o PostgreSQL e certifique-se de que o serviço esteja em execução.

É possível criar o banco pelo pgAdmin:

1. Abra o pgAdmin e conecte-se ao servidor PostgreSQL instalado.
2. No painel à esquerda, expanda o servidor e clique com o botão direito em **Databases**.
3. Selecione **Create → Database...**.
4. No campo **Database**, informe `harmoniq`.
5. Mantenha o proprietário padrão ou selecione o usuário que será utilizado na conexão.
6. Clique em **Save**.

Como alternativa, se o comando `psql` estiver disponível no terminal, execute:

```powershell
psql -U postgres -h localhost -c "CREATE DATABASE harmoniq;"
```

Nesse exemplo, `postgres` é o usuário utilizado para acessar o PostgreSQL. Caso utilize outro usuário, substitua-o no comando.

#### 2.2. Configurar as variáveis de ambiente

Acesse o diretório do backend:

```powershell
cd backend
```

Crie o arquivo `.env` a partir do modelo disponibilizado no repositório:

```powershell
Copy-Item .env.example .env
```

Abra o arquivo `.env` e configure os valores:

```env
DATABASE_URL=postgresql+psycopg://postgres:SUA_SENHA@localhost:5432/harmoniq

JWT_SECRET_KEY=uma-chave-secreta
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Descrição das variáveis:

| Variável | Descrição |
|---|---|
| `DATABASE_URL` | Endereço de conexão com o PostgreSQL. Informe o usuário, a senha, o endereço, a porta e o nome do banco de dados. |
| `JWT_SECRET_KEY` | Chave secreta utilizada para assinar e validar os tokens de autenticação. |
| `JWT_ALGORITHM` | Algoritmo utilizado na assinatura dos tokens. O padrão é `HS256`. |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Tempo de validade dos tokens de acesso, em minutos. O padrão é `60`. |

Substitua `SUA_SENHA` pela senha do usuário configurado no PostgreSQL. Caso utilize outro usuário, endereço, porta ou nome de banco, ajuste a URL de conexão.

A chave `JWT_SECRET_KEY` deve ser substituída por um valor próprio, aleatório e mantido em segredo. É possível gerar uma chave utilizando Python:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copie o valor gerado para a variável `JWT_SECRET_KEY` no arquivo `.env`.

**Importante:** não compartilhe o arquivo `.env` nem envie suas senhas e chaves secretas para o repositório. O arquivo `.env.example` contém apenas valores de referência.

### 3. Configurar e iniciar o backend

Com o terminal na pasta `backend/`, crie um ambiente virtual:

```powershell
python -m venv .venv
```

Ative-o:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

#### 3.1. Criar as tabelas do banco de dados

Com o arquivo `.env` configurado e o ambiente virtual ativado, execute:

```powershell
alembic upgrade head
```

Esse comando aplica as migrações do Alembic e cria a estrutura do banco de dados conforme a versão mais recente do projeto.

#### 3.2. Inserir os dados iniciais

Após aplicar as migrações, execute o script responsável por preparar os dados básicos:

```powershell
python -m src.database.seed
```

Esse procedimento cadastra as notas musicais, as qualidades de acordes e os acordes correspondentes utilizados pela aplicação.

O script verifica os registros existentes antes de inserir novos dados e atualiza determinadas informações quando necessário. Portanto, pode ser executado novamente sem duplicar os registros básicos.

**Observação:** esse procedimento não importa um catálogo de músicas. As músicas são adicionadas posteriormente por meio das funcionalidades de contribuição da aplicação.

#### 3.3. Iniciar a API

Ainda na pasta `backend/`, com o ambiente virtual ativado, execute:

```powershell
uvicorn src.index:app --reload
```

O servidor ficará disponível em:

- API: `http://127.0.0.1:8000`
- Documentação interativa: `http://127.0.0.1:8000/docs`

Mantenha esse terminal aberto enquanto utilizar a aplicação.


### 4. Configurar e iniciar o frontend

Em outro terminal, a partir do diretório `backend/`, acesse o diretório do frontend:

```powershell
cd ..\frontend
```

Copie o arquivo `.env.example` para `.env`:

```powershell
Copy-Item .env.example .env
```

O arquivo `.env.example` contém a configuração da URL da API:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Instale as dependências:

```powershell
npm install
```

Inicie o servidor de desenvolvimento:

```powershell
npm run dev
```

O frontend estará disponível no endereço exibido pelo Vite no terminal, geralmente `http://localhost:8080`.


### 5. Configurar o reconhecimento de áudio (BTC)

O BTC é executado pelo backend como um processo Python separado. Ele não precisa ser iniciado em outro servidor ou terminal: quando uma requisição de transcrição chega à API, o backend chama o script `btc/transcrever_audio.py`.

Apesar de estar dentro do repositório HarmoniQ, o BTC possui dependências próprias. Por esse motivo, é necessário criar um segundo ambiente virtual, dentro da pasta `btc/`. Esse ambiente é independente de `backend/.venv` e deve permanecer em `btc/.venv`, pois o backend procura o interpretador Python nesse caminho.

Abra outro terminal na raiz do repositório e execute:

```powershell
cd btc
py -3.11 -m venv .venv
```

Ative o ambiente virtual do BTC:

```powershell
.\.venv\Scripts\Activate.ps1
```

Atualize o instalador de pacotes:

```powershell
python -m pip install --upgrade pip
```

Instale as dependências necessárias ao modelo:

```powershell
python -m pip install torch "numpy<2" pandas pyrubberband librosa pyyaml mir_eval pretty_midi
```

O PyTorch pode exigir uma instalação específica conforme o sistema e o hardware utilizado. Caso a instalação padrão não seja adequada ao computador, consulte as instruções oficiais de instalação do [PyTorch](https://pytorch.org/get-started/locally/).

O FFmpeg também deve estar instalado e disponível no `PATH` do Windows. Ele é utilizado pelo backend para converter formatos de áudio que não são processados diretamente pelo BTC.

**Importante:** não crie o ambiente virtual do BTC dentro de `backend/`. O caminho esperado pelo backend é `btc/.venv/`. No Windows, a integração atual utiliza o executável `btc/.venv/Scripts/python.exe`.

## Testes

Os testes automatizados do backend utilizam o `pytest`, incluído nas dependências de `backend/requirements.txt`.

Para executar os testes, abra um terminal na raiz do repositório e acesse o diretório `backend/`:

```powershell
cd backend
```

Ative o ambiente virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```
Com o ambiente virtual ativado e a partir do diretório `backend/`, execute:

```powershell
python -m pytest
```

Os testes abrangem, entre outros aspectos:

- Normalização de cifras e conversão de progressões harmônicas;
- Busca por sequência e por repertório;
- Autenticação e autorização;
- Gerenciamento de músicas e acordes;
- Envio, aprovação e rejeição de solicitações;
- Processamento de áudio e tratamento de falhas.

## Objetivo acadêmico

O HarmoniQ foi desenvolvido como Trabalho de Conclusão de Curso, explorando a aplicação de técnicas de processamento de áudio, reconhecimento de acordes e comparação de progressões harmônicas em um sistema web voltado à descoberta musical.

## Licença

Este projeto está disponibilizado sob a licença [MIT](LICENSE).