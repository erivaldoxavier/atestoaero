# Deploy demo publica - AtestoAero

Este guia coloca o MVP em uma VPS simples com Docker Compose, Caddy HTTPS automatico e URL publica para demonstracao institucional.

## Objetivo

Publicar uma demo em:

```text
https://demo.atestoaero.com.br
```

Assim, o QR code do atestado e o portal publico abrem no celular de participantes da reuniao.

## Requisitos

- VPS Linux com Docker e Docker Compose plugin.
- Porta 80 e 443 liberadas no firewall.
- DNS do subdominio `demo.atestoaero.com.br` apontando para o IP da VPS.
- Repositorio GitHub acessivel na VPS.

## DNS

No Cloudflare ou provedor DNS:

```text
Tipo: A
Nome: demo
Valor: <IP_DA_VPS>
Proxy: DNS only no primeiro deploy
```

Depois que o Caddy emitir o certificado, o proxy Cloudflare pode ser ativado se desejado.

## Instalar na VPS

```bash
git clone https://github.com/erivaldoxavier/atestoaero.git
cd atestoaero
cp .env.demo.example .env
```

Edite o `.env` e troque:

```text
SECRET_KEY
POSTGRES_PASSWORD
MINIO_ROOT_PASSWORD
CADDY_EMAIL
```

Gerar uma chave Django:

```bash
python3 - <<'PY'
from secrets import token_urlsafe
print(token_urlsafe(64))
PY
```

## Subir a demo

```bash
docker compose build
docker compose --profile proxy up -d app worker backup-postgres backup-minio caddy
docker compose exec app python manage.py seed_mvp
docker compose exec app python manage.py healthcheck_atestoaero
```

O healthcheck local pode manter avisos esperados:

```text
Assinatura digital - stub local; homologar ICP-Brasil para producao
```

Em demo publica, nao deve haver avisos de `DEBUG=true` ou `SECRET_KEY` de desenvolvimento.

## Validar no navegador

Abra:

```text
https://demo.atestoaero.com.br
```

Login demo:

```text
usuario: demo@atestoaero.com.br
senha: Atesto@2026
```

## Gerar dossie demo com KML

Na demo, envie o arquivo:

```text
sample_smartfarm.kml
```

Depois abra:

```text
Dashboard -> Dossie
```

Para reuniao institucional, valide:

- URL publica no dossie.
- Portal publico abre sem login.
- PDF baixa normalmente.
- QR code aponta para `https://demo.atestoaero.com.br/verify/...`.
- Pacote regulatorio JSON baixa.
- Fonte dos dados aparece como `dji-cloud-kml`.

## Checklist antes da reuniao

- `https://demo.atestoaero.com.br/login/` abre com cadeado HTTPS.
- QR code do atestado abre no celular fora da rede local.
- Dossie Regulatorio do Voo tem mapa, hashes, documentos e auditoria.
- Dashboard, detalhe e dossie mostram o AtestoAero AI Risk.
- Pacote regulatorio JSON contem `drift_risk_prediction`.
- Healthcheck executado no dia da apresentacao.
- Explicar claramente: assinatura ICP-Brasil ainda em modo `stub` ate homologacao Bry/Soluti.
- Explicar claramente: rota recomendada DJI Agras T40/T50 e exportacao estruturada SmartFarm/AGMS; `.DAT` binario fica como contingencia tecnica.

## Atualizar demo

```bash
git pull
docker compose build app worker
docker compose --profile proxy up -d app worker caddy
docker compose exec app python manage.py migrate
docker compose exec app python manage.py collectstatic --noinput
docker compose exec app python manage.py healthcheck_atestoaero
```

## Backup

Os servicos `backup-postgres` e `backup-minio` rodam diariamente por padrao e gravam em `./backups`.

Antes de piloto real, sincronize `./backups` para armazenamento externo, como S3, B2 ou Glacier.

