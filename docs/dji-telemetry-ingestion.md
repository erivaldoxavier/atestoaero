# Estrategia de ingestao DJI Agras

## Decisao do MVP

O AtestoAero deve ficar preparado para uma futura integracao DJI SmartFarm/API, mas a implementacao imediata continua baseada em importacao robusta de arquivos exportaveis.

Essa decisao reduz custo, evita dependencia contratual com a DJI no MVP e preserva o ponto central do produto: cadeia de custodia, hash, auditoria, conformidade e verificacao publica do atestado.

## Caminho atual

Entrada suportada no MVP:

- CSV/TXT exportado por aplicativo, controle, parceiro de telemetria ou planilha operacional.
- KML com trilha/rota da operacao.
- DAT binario DJI apenas quando houver decoder homologado configurado em `DJI_DAT_DECODER_COMMAND`.

Todo arquivo importado segue a mesma cadeia:

1. Armazenamento do arquivo bruto.
2. Calculo de SHA-256 do arquivo original.
3. Normalizacao para contrato canonico de telemetria.
4. Persistencia dos pontos extraidos.
5. Geração do resumo geografico.
6. Regras de conformidade.
7. PDF, QR code, portal publico e auditoria.

## Contrato canonico de telemetria

Campos canonicos por ponto:

```json
{
  "timestamp": "2026-06-25T14:03:21-03:00",
  "latitude": -16.7671234,
  "longitude": -47.6134567,
  "altitude_m": 4.2,
  "speed_kmh": 18.5,
  "swath_width_m": 7.5,
  "flow_l_min": 2.4,
  "pressure_bar": 3.1
}
```

Campos obrigatorios:

- `timestamp`
- `latitude`
- `longitude`

Campos opcionais, mas recomendados:

- `altitude_m`
- `speed_kmh`
- `swath_width_m`
- `flow_l_min`
- `pressure_bar`

## Preparacao para DJI SmartFarm/API

Quando houver acesso formal a uma API DJI ou parceiro autorizado, a integracao deve converter os eventos recebidos para o mesmo contrato canonico acima.

Endpoints futuros recomendados:

```text
POST /api/ingest/dji/operations/
POST /api/ingest/dji/telemetry/
POST /api/ingest/dji/files/
```

Regras para a API futura:

- Autenticacao por OAuth ou token de integracao por operador.
- Registro do payload bruto recebido.
- Hash por lote/evento.
- Idempotencia por `external_operation_id` e `external_point_id`.
- Auditoria de cada lote de ingestao.
- Reprocessamento seguro sem apagar o arquivo bruto original.

## MQTT

MQTT fica como opcao futura para rastreadores externos ou modulos IoT independentes.

Nao e prioridade do MVP porque aumenta custo de campo, suporte tecnico e superficie operacional. Para o AtestoAero, MQTT deve ser tratado como evidencia complementar, nao como dependencia principal para a primeira demonstracao institucional.

## TimescaleDB

PostgreSQL comum atende o MVP e a demonstracao. TimescaleDB deve ser avaliado quando houver ingestao continua de muitos drones com telemetria segundo a segundo.

Gatilhos para evoluir:

- Alto volume de pontos por dia.
- Consultas temporais lentas.
- Necessidade de agregacoes por periodo, frota, operador ou regiao.

## Mensagem institucional

O AtestoAero nao depende de descriptografar arquivos proprietarios para entregar valor. Ele aceita evidencias exportaveis, preserva o arquivo original, normaliza a telemetria, calcula hashes, registra auditoria imutavel e gera atestado verificavel.

Essa arquitetura permite iniciar com baixo custo e evoluir para DJI SmartFarm/API ou parceiro de telemetria sem trocar o nucleo do cartorio digital.
