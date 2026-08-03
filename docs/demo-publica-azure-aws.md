# Demo publica institucional - Azure ou AWS

Este documento orienta a publicacao do AtestoAero fora do `localhost`, com foco em uma demo segura, barata e convincente para reuniao com SINDAG, MAPA, ANAC, CNI, operadores e parceiros.

## Objetivo da demo publica

Disponibilizar uma URL como:

```text
https://demo.atestoaero.com.br
```

Com isso:

- O QR code do atestado abre no celular de qualquer participante da reuniao.
- O portal publico valida o atestado sem login.
- O Dossie Regulatorio do Voo fica acessivel para demonstracao.
- O pacote JSON mostra hashes, auditoria, ICA 100-40, MAPA 298/2021 e IA preditiva.

## Recomendacao pratica

Para a primeira demo publica, use uma VM simples com Docker Compose.

### Opcao A - Azure

Recomendada quando a narrativa comercial for startup, relacao institucional e futura candidatura ao Microsoft for Startups.

- VM: `Standard_B2s`.
- Regiao: `Brazil South`.
- Sistema: Ubuntu LTS.
- Portas: `80`, `443`, `22`.
- DNS: Cloudflare apontando `demo.atestoaero.com.br` para o IP publico.

### Opcao B - AWS

Recomendada quando o criterio principal for baixo custo e simplicidade operacional.

- Produto inicial: Lightsail ou EC2 pequena.
- Tamanho: 2 vCPU e 4 GB RAM.
- Sistema: Ubuntu LTS.
- Portas: `80`, `443`, `22`.
- DNS: Cloudflare apontando `demo.atestoaero.com.br` para o IP publico.

## Arquitetura da demo

```text
Usuario / QR code
  -> Cloudflare DNS
  -> Caddy HTTPS
  -> Django + Gunicorn
  -> PostgreSQL + MinIO + Django-Q worker
```

A demo continua sem Kubernetes, sem Redis pago e sem frontend desacoplado.

## Variaveis obrigatorias no .env

Nunca reutilize segredos locais de desenvolvimento em ambiente publico.

Obrigatorio ajustar:

```text
DEBUG=false
SECRET_KEY=<chave forte>
ALLOWED_HOSTS=demo.atestoaero.com.br
CSRF_TRUSTED_ORIGINS=https://demo.atestoaero.com.br
ATESTOAERO_PUBLIC_BASE_URL=https://demo.atestoaero.com.br
CADDY_DOMAIN=demo.atestoaero.com.br
CADDY_EMAIL=<email administrativo>
POSTGRES_PASSWORD=<senha forte>
MINIO_ROOT_PASSWORD=<senha forte>
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SIGNATURE_PROVIDER=stub
```

Para demo com assinatura Bry em homologacao, use `SIGNATURE_PROVIDER=bry` e os endpoints de homologacao (`cloud-hom` + `hub2.hom`) com certificado KMS emitido no mesmo ambiente. Declare claramente que a assinatura esta em homologacao. Para piloto juridico produtivo, trocar para certificado ICP-Brasil definitivo e endpoints de producao.

## Comandos de subida

Na VM:

```bash
git clone https://github.com/erivaldoxavier/atestoaero.git
cd atestoaero
cp .env.demo.example .env
nano .env
docker compose build
docker compose --profile proxy up -d app worker backup-postgres backup-minio caddy
docker compose exec app python manage.py migrate
docker compose exec app python manage.py seed_mvp
docker compose exec app python manage.py healthcheck_atestoaero
docker compose exec app python manage.py demo_readiness_atestoaero
```

## Checklist de validacao antes da reuniao

- `https://demo.atestoaero.com.br` abre com HTTPS.
- Login demo funciona.
- Upload do `sample_smartfarm.kml` processa em background.
- Dashboard mostra semaforo e coluna `Risco IA`.
- Detalhe do voo mostra mapa Leaflet e `AtestoAero AI Risk`.
- Dossie Regulatorio do Voo mostra MAPA 298/2021, ICA 100-40/2026, hashes, auditoria, documentos e IA preditiva.
- PDF do dossie abre no navegador.
- Portal publico `/verify/<uuid>/` abre sem login.
- QR code aponta para `https://demo.atestoaero.com.br/verify/<uuid>/`.
- Pacote JSON contem `drift_risk_prediction`.
- Healthcheck nao acusa `DEBUG=true` nem chave de desenvolvimento.
- `demo_readiness_atestoaero` passa com no maximo aviso esperado de assinatura Bry em homologacao.

## Narrativa comercial da IA preditiva

Use a seguinte formulacao:

```text
O AtestoAero usa IA preditiva explicavel para estimar risco operacional e regulatorio de deriva,
combinando telemetria, clima, bula, dose, altura de voo, documentos, distancia ambiental e historico
da operacao. O score e versionado, auditavel e entra no Dossie Regulatorio do Voo.
```

## Ponto de atencao Bry

Para demo institucional, o caminho preferencial agora e usar Bry/PAdES em homologacao e informar isso com sobriedade. O modo stub fica apenas como contingencia se a Bry estiver indisponivel.

Para piloto juridico real, antes de apresentar como assinatura ICP-Brasil efetiva:

- Token OAuth deve vir do mesmo ambiente do endpoint de assinatura.
- Em homologacao Bry, usar `cloud-hom` com `hub2.hom`.
- Certificado KMS precisa estar emitido/vinculado com cadeia completa.
- O PDF precisa retornar assinado em PAdES.
- O protocolo/metadados da Bry devem aparecer no atestado e no portal publico.
- Rodar `demo_readiness_atestoaero --verification-id <uuid>` e guardar o resultado do teste.

## Custo esperado

Para a demo:

- VM 2 vCPU / 4 GB RAM.
- Cloudflare Free.
- MinIO local.
- PostgreSQL local.
- Backups locais com copia externa manual ou automatizada.

Meta: manter abaixo de R$ 400/mes no primeiro ano, sem servicos gerenciados caros ate haver piloto pago.
