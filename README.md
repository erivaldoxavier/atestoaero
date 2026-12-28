# AtestoAero MVP

MVP tecnico do AtestoAero, Cartorio Digital da Deriva para pulverizacao aérea com drones agrícolas.

## O que ja funciona

- Django 5 em Docker.
- PostgreSQL 16 em container.
- CRUD administrativo de drones, bulas, voos, telemetria, conformidade, certificados e auditoria.
- Upload persistente de exportacoes DJI Agras em TXT/CSV e KML.
- Parser de telemetria CSV/TXT: timestamp, latitude, longitude, altitude, velocidade, largura de faixa, vazao e pressao.
- Parser KML para evidência geografica de trilhas exportadas da nuvem/controle DJI.
- Motor de regras por bula: vento, temperatura, umidade e distancia de corpo d'agua.
- Semaforo de deriva: verde, amarelo e vermelho.
- Geracao de PDF do atestado com hashes e protocolo de assinatura demo.
- Portal publico de verificacao por UUID.
- Publicacao controlada da consulta por 90 dias, privada por padrao e com revogacao imediata.
- Dashboard, upload e detalhe operacional protegidos por login.
- Mapa Leaflet com trilha, inicio/fim e bounding box da operacao.
- MinIO/S3 para logs e PDFs, com bucket versionado.
- Adaptador de assinatura PAdES/ICP-Brasil por provedor configuravel.
- Processamento assincrono com Django-Q2 usando PostgreSQL como broker ORM, sem Redis.
- Polling HTMX no dashboard e no detalhe do voo para acompanhar a fila.
- Backup automatico de PostgreSQL e MinIO com retencao local.
- Proxy Caddy opcional para HTTPS automatico em VPS.
- Auditoria encadeada por hash para cadeia de custodia.
- Modulo de documentos do operador com upload, hash SHA-256, alertas de vencimento e auditoria.
- Downloads de documentos e PDFs servidos por views autenticadas, sem exposicao direta do bucket.
- Evidencia documental congelada por voo: CAFir, seguro, habilitacao ANAC e registro do drone entram no atestado, no portal publico e no hash dos dados.
- Pacote regulatorio JSON por voo, com integridade do certificado, cadeia de auditoria, documentos, regras, telemetria e evidencias geograficas.
- Dossie institucional do atestado em uma tela unica, reunindo operacao, mapa, PDF, documentos, hashes, auditoria e exportacao regulatoria.
- Validador da cadeia imutavel de auditoria por previous_hash/event_hash.
- Contrato configuravel para decoder externo de `.DAT` DJI Agras.

## Rodar

Crie o arquivo de ambiente a partir do exemplo:

```bash
cp .env.example .env
```

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

```bash
docker compose up --build -d
docker compose exec app python manage.py seed_mvp
# Opcional, apenas local/demo: seed_mvp --demo-user com ATESTOAERO_DEMO_PASSWORD definido no ambiente.
```

Se o Docker no Windows falhar no `docker compose build` por causa do caminho da pasta com acento, use:

```bash
docker build -t atestoaero-local .
docker compose up -d --no-build
```

Abra:

```text
http://localhost:8000
```

Login demo (somente ambiente local/demonstração, criado explicitamente):

```bash
docker compose exec -e ATESTOAERO_DEMO_PASSWORD="<senha-forte-local>" app python manage.py seed_mvp --demo-user
```

O usuário demo é comum, sem acesso ao Admin. Não use senha conhecida nem reutilize credencial de produção.

Console MinIO local: `http://localhost:9001` (use as credenciais definidas no seu `.env` local; não versione senhas).

CSV de teste:

```text
sample_telemetry.csv
```

KML de teste:

```text
sample_smartfarm.kml
```

## Ambiente e seguranca

O arquivo `.env` nao deve ser versionado. Antes de deploy em VPS, ajuste pelo menos:

```text
SECRET_KEY
DEBUG=false
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
ATESTOAERO_PUBLIC_BASE_URL
POSTGRES_PASSWORD
MINIO_ROOT_PASSWORD
SIGNATURE_API_TOKEN
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
```

Objetos no MinIO permanecem privados. O sistema nao publica o bucket nem usa URLs permanentes para documentos, telemetria ou PDFs. A consulta por QR Code nasce privada, pode ser publicada pelo responsavel por um prazo configuravel em `PUBLIC_LINK_TTL_DAYS` e pode ser revogada a qualquer momento. A pagina publica usa uma lista positiva de campos e nao entrega coordenadas, propriedade rural, operador, serial da aeronave, identificadores documentais ou arquivos.

Em ambiente público, use `SECURE_SSL_REDIRECT=true`, cookies seguros e uma `SECRET_KEY` aleatória. O Django aceita `X-Forwarded-Proto` do Caddy para reconhecer requisições HTTPS encaminhadas pelo proxy e bloqueia a inicialização quando uma URL pública é combinada com `DEBUG=true` ou cookies inseguros.

## Caddy e HTTPS

O Caddy fica em profile opcional para nao interferir no desenvolvimento local:

```bash
docker compose --profile proxy up -d --no-build
```

Para VPS, configure no `.env`:

```text
DEBUG=false
ALLOWED_HOSTS=atestoaero.com.br,www.atestoaero.com.br
CSRF_TRUSTED_ORIGINS=https://atestoaero.com.br,https://www.atestoaero.com.br
ATESTOAERO_PUBLIC_BASE_URL=https://atestoaero.com.br
CADDY_DOMAIN=atestoaero.com.br
CADDY_EMAIL=admin@atestoaero.com.br
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
APP_PORT=127.0.0.1:8000
POSTGRES_PORT=127.0.0.1:5432
MINIO_API_PORT=127.0.0.1:9000
MINIO_CONSOLE_PORT=127.0.0.1:9001
AWS_S3_CUSTOM_DOMAIN=
AWS_QUERYSTRING_AUTH=true
```

O Caddy serve `/static/*` a partir de `./staticfiles` e envia o restante para o Django. O MinIO não é publicado pelo proxy; arquivos privados são entregues apenas por views autenticadas.

## Demo publica

Para reunioes institucionais, o caminho recomendado e publicar `demo.atestoaero.com.br` com HTTPS e QR code acessivel no celular:

- Guia generico de VPS: [docs/deploy-demo.md](docs/deploy-demo.md)
- Guia Azure para startup: [docs/deploy-azure-demo.md](docs/deploy-azure-demo.md)
- Ambiente Azure: `.env.azure.example`
- Checklist Microsoft for Startups: [docs/microsoft-startups-checklist.md](docs/microsoft-startups-checklist.md)

## Validacao

```bash
docker compose exec app python manage.py check
docker compose logs --tail=80 worker
```

O container `worker` roda `python manage.py qcluster`. O app aplica migrations e possui healthcheck; o worker so inicia depois que o app estiver saudavel, evitando corrida de migrations.

## Diagnostico operacional

Rode o healthcheck do AtestoAero para validar banco, migrations, MinIO, bucket versionado, Django-Q, backups, assinatura e configuracoes criticas:

```bash
docker compose exec app python manage.py healthcheck_atestoaero
```

Para teste ativo de escrita/leitura no MinIO e ping real no worker:

```bash
docker compose exec app python manage.py healthcheck_atestoaero --deep
```

Em ambiente local e esperado aparecerem avisos para `DEBUG=true`, `SECRET_KEY` de desenvolvimento e assinatura `stub`. Em producao, esses avisos devem ser resolvidos antes de apresentar o sistema como pronto.

### Prontidão para demo institucional

Antes de reunião com SINDAG, MAPA, ANAC, operadores ou parceiros, rode a checagem de demo. Ela valida um voo processado existente, portal público, PDFs, dossiê, pacote JSON, hashes, IA preditiva, ICA 100-40, cadeia de auditoria e evidência de assinatura.

```bash
docker compose exec app python manage.py demo_readiness_atestoaero
```

Para validar um atestado específico:

```bash
docker compose exec app python manage.py demo_readiness_atestoaero --verification-id <uuid-do-atestado>
```

Com Bry em homologação, o resultado esperado é `WARN` com aviso de ambiente de homologação. Para uma demo produtiva com validade jurídica, esse aviso deve desaparecer após troca para certificado ICP-Brasil definitivo e endpoint de produção.

## Backup e restore

O compose sobe dois servicos de backup:

```text
backup-postgres: gera pg_dump custom em ./backups/postgres/<timestamp>/
backup-minio: espelha objetos atuais e manifesto de versoes em ./backups/minio/<timestamp>/
```

Por padrao, ambos executam um backup ao iniciar e repetem a cada 24 horas:

```text
BACKUP_INTERVAL_SECONDS=86400
BACKUP_RETENTION_DAYS=14
BACKUP_RETENTION_COUNT=14
```

No PostgreSQL a retencao usa dias. No MinIO a retencao usa quantidade de snapshots locais, porque a imagem `minio/mc` e propositalmente pequena.

Rodar backup manual unico:

```bash
docker compose run --rm -e BACKUP_RUN_ONCE=true backup-postgres
docker compose run --rm -e BACKUP_RUN_ONCE=true backup-minio
```

Validar os arquivos:

```bash
docker compose exec backup-postgres ls -R /backups/postgres
docker compose exec backup-minio ls -R /backups/minio
```

Restaurar PostgreSQL manualmente:

```bash
docker compose run --rm -e RESTORE_DUMP=/backups/postgres/<timestamp>/atestoaero.dump backup-postgres sh /scripts/restore-postgres.sh
```

Restaurar MinIO manualmente:

```bash
docker compose run --rm -e RESTORE_SOURCE=/backups/minio/<timestamp>/atestoaero backup-minio /scripts/restore-minio.sh
```

### Teste automatizado de restore

O projeto inclui um ambiente isolado de restore em `docker-compose.restore-test.yml`. Ele usa volumes separados e portas alternativas, restaura o ultimo backup PostgreSQL + MinIO e valida a integridade dos certificados restaurados.

No Windows PowerShell:

```powershell
.\scripts\restore-test.ps1
```

No Linux/VPS:

```bash
sh scripts/restore-test.sh
```

Para manter o ambiente restaurado no ar apos o teste:

```powershell
.\scripts\restore-test.ps1 -KeepEnvironment
```

Servicos/portas do restore-test:

```text
restore-db:    localhost:15432
restore-minio: localhost:19000
console MinIO: localhost:19001
```

Em producao, a pasta `./backups` deve ser sincronizada para armazenamento externo de baixo custo, como S3 Glacier, Backblaze B2 ou outro bucket S3.
Para preservacao juridica mais forte dos objetos, use tambem replicacao para bucket externo com versionamento e Object Lock/WORM. O backup local do MinIO espelha os objetos atuais e grava um manifesto das versoes existentes no bucket.

## Assinatura digital ICP-Brasil

Em desenvolvimento local, o compose usa:

```text
SIGNATURE_PROVIDER=stub
```

Esse modo preserva o fluxo tecnico, hashes, QR code e auditoria, mas nao aplica assinatura ICP-Brasil real.

Para homologar com um provedor PAdES, configure:

```text
SIGNATURE_PROVIDER=bry
SIGNATURE_API_URL=https://hub2.bry.com.br/fw/v1/pdf/kms/lote/assinaturas
SIGNATURE_AUTH_MODE=oauth_client_credentials
SIGNATURE_OAUTH_TOKEN_URL=https://cloud.bry.com.br/token-service/jwt
SIGNATURE_OAUTH_CLIENT_ID=client-id
SIGNATURE_OAUTH_CLIENT_SECRET=client-secret
SIGNATURE_OAUTH_AUTH_METHOD=body
SIGNATURE_PADES_PROFILE=ADRB
SIGNATURE_API_AUTH_HEADER=Authorization
SIGNATURE_API_AUTH_PREFIX=Bearer
SIGNATURE_API_REQUEST_MODE=multipart_json_file
SIGNATURE_API_JSON_ROOT_FIELD=dados_assinatura
SIGNATURE_API_FILE_FIELD=documento[0]
SIGNATURE_API_EXTRA_HEADERS={"kms_type":"BRYKMS"}
SIGNATURE_API_PAYLOAD_TEMPLATE={"dados_assinatura":{"perfil":"{{profile}}","algoritmoHash":"SHA256","kms_data":"{{kms_data}}"}}
SIGNATURE_KMS_CERTIFICATE_UUID=uuid-do-certificado-no-painel-bry
SIGNATURE_KMS_PIN_BASE64=pin-do-compartimento-em-base64
```

Tambem e possivel usar `SIGNATURE_PROVIDER=soluti` ou `SIGNATURE_PROVIDER=generic`. O adaptador aceita autenticacao por token fixo ou OAuth `client_credentials`, envio `multipart/form-data`, `json_base64`, `form_json`, `multipart_json` ou `multipart_json_file`, sempre com `verification_id`, `data_sha256`, `signature_format=PAdES` e perfil PAdES configuravel. A resposta pode ser PDF binario ou JSON com o PDF assinado em base64. Depois da assinatura, o hash SHA-256 registrado e sempre o do PDF assinado final.

Na BRy, o PIN e a senha de autorizacao do compartimento e deve ser enviado em Base64. O UUID do certificado fica no painel em `Certificado Digital > Gerenciar` e o campo tecnico enviado em `kms_data` e `uuid_cert`. Para o endpoint PDF/KMS, use um perfil PAdES aceito pela API, como `ADRB`.

Se o provedor exigir um corpo JSON especifico, configure `SIGNATURE_API_PAYLOAD_TEMPLATE` com placeholders como `{{pdf_base64}}`, `{{filename}}`, `{{verification_id}}`, `{{data_sha256}}` e `{{profile}}`. Para conferir o payload sem chamar a API nem expor o PDF completo:

```bash
docker compose exec app python manage.py preview_icp_payload
```

Para verificar se a conta BRy ja possui compartimento/chave/certificado KMS disponivel:

```bash
docker compose exec app python manage.py inspect_bry_kms
```

Depois de preencher `SIGNATURE_KMS_CERTIFICATE_UUID` e `SIGNATURE_KMS_PIN_BASE64` ou `SIGNATURE_KMS_PIN`, valide a configuracao local sem chamar a BRy:

```bash
docker compose exec app python manage.py validate_bry_kms_config
```

Use `.env.icp.example` como base e siga o checklist em `docs/homologacao-icp-brasil.md`.

Teste primeiro apenas o token OAuth, sem consumir envio de assinatura:

```bash
docker compose exec app python manage.py test_icp_token
```

Teste tecnico de homologacao do provedor configurado:

```bash
docker compose exec app python manage.py test_icp_signature --strict
```

Esse comando gera um PDF minimo de homologacao e chama o provedor configurado. Sem credenciais reais, ele deve falhar de forma explicita; com Bry/Soluti homologado, deve retornar protocolo, hash do PDF assinado, salvar uma copia em `output/pdf/homologacao-icp-brasil-assinado.pdf` e detectar marcadores basicos de assinatura PDF/PAdES.

## Estratégia DJI Agras T40/T50

Para drones Agras T40/T50, a rota recomendada do AtestoAero é priorizar dados estruturados exportados pela nuvem/controle DJI, como CSV/TXT e KML. Essa abordagem reduz dependência de engenharia reversa de arquivos binários `.DAT` e é mais defensável para piloto institucional.

Fluxo recomendado:

```text
Piloto sincroniza controle/app DJI SmartFarm/AGMS
-> exporta ou integra dados estruturados
-> AtestoAero importa CSV/TXT/KML
-> gera dossie, mapa, hashes, PDF e portal publico
```

CSV/TXT é o formato preferido quando houver telemetria completa por ponto, com timestamp, coordenadas, altitude, velocidade, vazao e pressao. KML é aceito como evidência geográfica de trilha/mapa; quando o KML não possui timestamps por ponto, o sistema registra aviso no resumo extraído e usa horários sintéticos apenas para ordenar a trilha.

Uma integração direta via API/SDK da nuvem DJI deve ser tratada como etapa de homologação/parceria, pois depende de disponibilidade contratual, credenciais e escopo concedido pela DJI ou plataforma intermediária.

Detalhes do contrato canonico de telemetria e da evolucao futura para DJI SmartFarm/API estao em `docs/dji-telemetry-ingestion.md`.

## Parser DJI .DAT

`.DAT` binario fica como caminho secundario. Para usa-lo, configure um decoder externo homologado que converta o arquivo Agras para CSV/TXT:

```text
DJI_DAT_DECODER_COMMAND=/usr/local/bin/dji-agras-decode --input {input} --output {output}
DJI_DAT_DECODER_TIMEOUT=120
```

O comando deve gerar CSV/TXT com as colunas de telemetria aceitas pelo parser. Se `{output}` nao for usado, o stdout deve conter o CSV/TXT decodificado.

## Trilha regulatoria

Validar a cadeia imutavel de auditoria:

```bash
docker compose exec app python manage.py validate_audit_chain_atestoaero
```

Exportar pacote regulatorio JSON de um atestado:

```bash
docker compose exec app python manage.py export_regulatory_report <verification_id>
```

No dashboard, o detalhe operacional tambem possui o link `Baixar pacote regulatorio JSON`.

## Observacoes de produto

O provedor de assinatura esta como `stub-icp-brasil` para demonstracao. Para producao, e necessario contratar/homologar Bry, Soluti ou outro provedor ICP-Brasil e ajustar o adaptador conforme o contrato exato da API.

Arquivos `.DAT` binarios DJI sem decoder configurado sao rejeitados com mensagem clara. O caminho profissional preferencial e integrar exportacoes estruturadas da nuvem/controle; o decoder dedicado fica como contingencia tecnica.

## Documentacao institucional

Materiais executivos para reuniao com SINDAG, MAPA, ANAC, operadores, investidores e parceiros ficam em:

```text
docs/institucional/
```

Principais arquivos:

- `visao-executiva.md`
- `proposta-sindag.md`
- `roteiro-demonstracao.md`
- `seguranca-auditoria-regulatoria.md`
- `perguntas-frequentes.md`
- `checklist-reuniao.md`
