# SecureGo — triagem de alertas SAST

Aplicação web defensiva para organizar e revisar metadados de alertas de análise estática de código (SAST). O sistema simula um fluxo de engenharia de segurança: importar alertas, ordenar a fila, registrar decisões justificadas e analisar a evolução da revisão.

**Projeto independente de portfólio.** A demonstração contém 48 alertas fictícios, distribuídos em três projetos inventados. Não contém dados internos de laboratório, código-fonte externo, credenciais nem resultados de pesquisas reais.

**Demonstração online:** [SecureGo no Render](https://securego.onrender.com) · [Documentação da API](https://securego.onrender.com/docs).

Hospedagem no plano gratuito do Render: a primeira visita após inatividade pode demorar enquanto o serviço inicia. Utilize somente dados fictícios ou metadados cuja divulgação esteja autorizada.

## Funcionalidades

- Normalização de metadados JSON no formato `{"issues": [...]}` ou lista de alertas.
- Compatibilidade parcial com a estrutura de exportações de issues do SonarQube; não consulta o servidor nem executa análises SAST.
- Mapeamento de severidades legadas e de impactos de segurança reconhecidos; severidade desconhecida exige revisão.
- Deduplicação por projeto e chave do alerta, preservando decisões locais ao reimportar.
- Fila ordenada por situação e prioridade sugerida, busca e filtros.
- Classificação manual: a revisar, confirmado, falso positivo, resolvido ou risco aceito; justificativa obrigatória e histórico local.
- Indicadores por severidade, status e taxa de triagem.
- Exportação CSV da fila filtrada, com neutralização de fórmulas em células.
- API REST, validação de entradas, Docker e CI.

## Executar

Requer Python 3.10+.

```bash
git clone https://github.com/jofabio/securego.git
cd securego
python -m venv .venv
```

Ative o ambiente virtual (`.venv\Scripts\activate` no Windows ou `source .venv/bin/activate` no Linux/macOS).

```bash
python -m pip install -r requirements.txt
python -m uvicorn securescan.main:app --reload
```

Abra **http://127.0.0.1:8000**. A documentação interativa da API está em `/docs`.

### Docker (opcional)

```bash
docker build -t securescan .
docker run --rm -p 127.0.0.1:8000:8000 securescan
```

## Como utilizar

1. Abra a demonstração, ou importe o arquivo [examples/alerts.json](examples/alerts.json).
2. Filtre alertas e selecione um item na fila.
3. Consulte a severidade, regra, local indicado e base da prioridade.
4. Após revisão humana, registre uma classificação e a justificativa. Uma decisão não comprova tecnicamente a ocorrência nem a correção de uma vulnerabilidade.
5. Exporte a fila filtrada em CSV. Reimportar um alerta atualiza seus metadados sem apagar decisões locais.

O histórico completo é consultado na interface local. O CSV contém o estado e a última justificativa, não todas as entradas de histórico.

## Arquitetura

```mermaid
flowchart LR
    A["JSON de metadados"] --> B["FastAPI: validação e normalização"]
    C["Amostra fictícia"] --> B
    B --> D["Deduplicação e prioridade"]
    D --> E["Interface web"]
    E --> F["Decisão humana"]
    F --> G["LocalStorage: fila e histórico"]
    G --> H["Indicadores e exportação CSV"]
```

| Componente | Responsabilidade |
| --- | --- |
| `securescan/triage.py` | Normalização, regras de prioridade, campos permitidos e deduplicação |
| `securescan/demo.py` | Dados de demonstração determinísticos |
| `securescan/main.py` | FastAPI, endpoints de saúde, importação e demonstração |
| `static/` | Interface responsiva, estado local por navegador e exportação |
| `tests/` | Testes de regras de negócio e API |

## Como funciona a prioridade sugerida

| Severidade | Pontos base |
| --- | ---: |
| BLOCKER | 90 |
| CRITICAL | 75 |
| MAJOR | 55 |
| MINOR | 25 |
| INFO | 10 |
| UNKNOWN | Sem pontuação |

Soma-se 10 pontos para um alerta do tipo VULNERABILITY ou 5 para SECURITY_HOTSPOT, com teto de 100. Urgente: 85–100; alta: 65–84; média: 35–64; baixa: 0–34. A severidade desconhecida fica como "A classificar". Impactos de SECURITY com severidade reconhecida são usados somente quando não há severidade reconhecida no campo principal.

**Essa heurística é ilustrativa**, não é CVSS e não representa risco, explorabilidade, confiança, criticidade do ativo ou gravidade confirmada. Não foi validada em pesquisa empírica. O analista deve interpretar o contexto e verificar evidências antes de tomar decisões.

## API

| Método / rota | Finalidade |
| --- | --- |
| GET /health | Saúde do processo |
| GET /api/demo | Amostra normalizada |
| POST /api/import | Normalizar JSON de metadados |
| GET /docs | Documentação interativa |

Limites: 2 MiB e 1.000 alertas por importação; a interface limita a fila a 3.000 alertas. Os campos textuais são truncados a limites definidos. O servidor não persiste o payload. A aplicação não autentica usuários, não clona repositórios e não analisa código-fonte. O histórico reside no LocalStorage do navegador e pode ser perdido ao limpar dados, trocar de dispositivo ou restaurar a demonstração.

Não importe materiais sensíveis ou sem autorização, especialmente em uma implantação pública. O projeto é um protótipo educacional; para produção, seriam necessários autenticação, controle de acesso, auditoria persistente, política de dados, limites de requisições e validação independente das regras.

## Testes

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

O workflow de CI utiliza Python 3.10 e 3.12. A suíte inclui normalização, prioridade, deduplicação, entradas inválidas, limites e endpoints.
