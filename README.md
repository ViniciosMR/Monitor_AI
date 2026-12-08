# Monitor_AI

Monitoramento inteligente de infraestrutura para observar métricas do sistema, identificar condições fora do normal e apoiar a investigação de falhas por meio de análise de logs.

> Projeto acadêmico para portfólio. Os dados apresentados no GIF abaixo são fictícios.

<p align="center">
  <img src="docs/assets/monitor-ai-demo.gif" alt="Demonstração animada do painel Monitor_AI" width="900">
</p>

## Funcionalidades

- Painel responsivo com uso de CPU, memória, disco e rede, atualizado automaticamente.
- Alertas ativos para métricas que ultrapassam os limites configurados.
- Histórico de snapshots e ocorrências de alerta.
- Análise de logs por regras locais, com causas prováveis e recomendações.
- Integração opcional com uma API de LLM compatível com Chat Completions.
- Métricas no formato Prometheus e dashboard provisionado para Grafana.
- SQLite para execução local simples ou PostgreSQL na stack Docker.

## Tecnologias

| Tecnologia | Uso no projeto |
| --- | --- |
| Python | Coleta de métricas, regras de alerta e análise de logs |
| FastAPI | API HTTP, validação de entrada e documentação OpenAPI |
| psutil | Métricas de CPU, memória, disco e rede do host onde a API roda |
| SQLAlchemy | Persistência e acesso ao banco de dados |
| SQLite | Banco local sem serviço externo, usado por padrão |
| PostgreSQL | Banco persistente da composição Docker |
| Prometheus | Coleta periódica das métricas expostas pela API |
| Grafana | Dashboard de observabilidade provisionado automaticamente |
| HTML, CSS e JavaScript | Interface web responsiva, servida pela própria API |
| Docker Compose | Inicialização integrada da API, banco e ferramentas de observabilidade |
| httpx | Comunicação opcional com o serviço de LLM |

## Executar localmente

Requer Python 3.10 ou superior. No PowerShell, a partir da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abra:

- Painel: http://localhost:8000/
- Documentação interativa da API: http://localhost:8000/docs
- Verificação da API: http://localhost:8000/health

Por padrão, o projeto cria o arquivo `aiops.db` e usa SQLite. Não é necessário instalar ou iniciar um servidor de banco. Para selecionar outro volume no Windows, configure `MONITORED_DISK_PATH`, por exemplo:

```powershell
$env:MONITORED_DISK_PATH = "D:\"
```

## Executar com Docker

Requer Docker Desktop com Docker Compose. Defina senhas próprias no terminal antes de subir os serviços:

```powershell
$env:POSTGRES_PASSWORD = "defina-uma-senha-forte"
$env:GRAFANA_ADMIN_PASSWORD = "defina-outra-senha-forte"
docker compose up --build
```

Serviços disponíveis:

| Serviço | Endereço |
| --- | --- |
| Painel Monitor_AI | http://localhost:8000/ |
| Documentação da API | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (usuário `admin`) |

As portas do Compose são vinculadas ao localhost. No Docker, `psutil` mede o contêiner da API; para observar o host Windows ou outros servidores, execute um agente no host ou configure um exporter apropriado.

## Endpoints principais

| Método e rota | Descrição |
| --- | --- |
| `GET /` | Interface web |
| `GET /api/overview` | Métricas atuais e alertas ativos |
| `GET /api/metrics` | Métricas atuais em JSON |
| `GET /metrics` | Métricas para scrape do Prometheus |
| `GET /alerts` | Alertas ativos |
| `GET /api/alerts/history` | Histórico de alertas persistidos |
| `POST /api/logs/analyze` | Analisa logs e sugere causas e ações |
| `GET /api/logs/analyses` | Histórico de análises, sem o texto original |
| `GET /health` | Liveness da API |
| `GET /ready` | Verificação da conexão ao banco |

Exemplo de análise de logs:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/api/logs/analyze `
  -ContentType "application/json" `
  -Body '{"log_text":"ERROR database connection timed out"}'
```

O texto enviado para análise não é persistido. O resultado da análise é salvo localmente para consulta posterior.

## Alertas

Os limites padrão estão definidos em `app/services/alerts.py`:

| Métrica | Limite | Severidade |
| --- | ---: | --- |
| CPU | 85% | Alta |
| Memória | 85% | Alta |
| Disco | 90% | Crítica |

O monitor em segundo plano grava snapshots e ocorrências de alerta a cada 60 segundos. O intervalo pode ser alterado com `MONITOR_INTERVAL_SECONDS` (mínimo de 5 segundos).

## LLM opcional

Sem `LLM_API_KEY`, a análise é local e baseada em padrões conhecidos. Para habilitar um endpoint de LLM compatível, defina as variáveis de ambiente antes de iniciar a API:

```powershell
$env:LLM_API_KEY = "sua-chave"
$env:LLM_API_URL = "https://api.openai.com/v1/chat/completions"
$env:LLM_MODEL = "gpt-4o-mini"
```

Com essa opção habilitada, o texto enviado à rota de análise é encaminhado ao provedor configurado. Não configure chaves no código ou em arquivos versionados.

## Testes

```powershell
python -m unittest discover -s tests -v
```

## Estrutura

```text
app/
  main.py                 API e configuração do painel
  metrics.py              Coleta de métricas do host
  models.py               Modelos de persistência
  services/
    alerts.py             Regras e avaliação de alertas
    log_analysis.py       Regras locais e integração opcional com LLM
    monitoring.py         Ciclo de monitoramento em segundo plano
  static/                 Interface web
monitoring/               Configuração Prometheus e Grafana
tests/                    Testes unitários
docs/assets/               Demonstração animada do projeto
```
