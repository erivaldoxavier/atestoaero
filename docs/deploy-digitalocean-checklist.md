# Checklist DigitalOcean - Atesto Aero

Este checklist prepara uma demo publica estavel do Atesto Aero em uma VPS barata da DigitalOcean, com Docker Compose, PostgreSQL, MinIO, Django-Q e Caddy.

## Infra recomendada

- Produto: Droplet Ubuntu LTS.
- Tamanho inicial: 2 vCPU / 4 GB RAM.
- Disco: 50 GB ou mais.
- Regiao: escolha a menor latencia disponivel para Brasil.
- Firewall: liberar apenas 22, 80 e 443.
- DNS: `demo.atestoaero.com.br` apontando para o IP publico.

## Preparacao do servidor

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"
```

Saia do SSH e entre novamente para aplicar o grupo `docker`.

## Deploy

```bash
git clone https://github.com/erivaldoxavier/atestoaero.git
cd atestoaero
cp .env.production.example .env
nano .env
```

Troque obrigatoriamente:

- `SECRET_KEY`
- `POSTGRES_PASSWORD`
- `MINIO_ROOT_PASSWORD`
- `CADDY_EMAIL`
- dominio em `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `ATESTOAERO_PUBLIC_BASE_URL` e `CADDY_DOMAIN`
- credenciais Bry apenas quando for usar assinatura real

Gerar `SECRET_KEY`:

```bash
python3 - <<'PY'
from secrets import token_urlsafe
print(token_urlsafe(64))
PY
```

Subir a aplicacao:

```bash
COMPOSE_BAKE=false DOCKER_BUILDKIT=0 docker compose build
docker compose --profile proxy up -d app worker backup-postgres backup-minio caddy
docker compose exec app python manage.py migrate
docker compose exec app python manage.py collectstatic --noinput
docker compose exec app python manage.py seed_mvp
```

## QA obrigatorio

```bash
docker compose exec app python manage.py check
docker compose exec app python manage.py healthcheck_atestoaero
docker compose exec app python manage.py smoke_test_atestoaero
docker compose exec app python manage.py demo_readiness_atestoaero
docker compose exec app python manage.py validate_restore_atestoaero --limit 10
```

Resultado esperado:

- `check`: sem erros.
- `smoke_test_atestoaero`: `Resultado: OK`.
- `validate_restore_atestoaero`: OK, aceitando alertas de atestados legados pre-snapshot.
- `demo_readiness_atestoaero`: OK ou WARN apenas se Bry estiver em homologacao.
- `healthcheck_atestoaero`: sem aviso de `DEBUG=true` e sem `SECRET_KEY` de desenvolvimento.

## Validacao de reuniao

- Abrir `https://demo.atestoaero.com.br` em notebook.
- Abrir QR code do dossie em celular fora da rede local.
- Testar login demo.
- Testar upload de `sample_smartfarm.kml`.
- Abrir dashboard, detalhe do voo, documentos, dossie, portal publico e PDF.
- Baixar pacote regulatorio JSON.
- Confirmar que a URL publica aparece no QR code e no PDF.
- Explicar claramente se a assinatura esta em homologacao Bry ou producao.

## Operacao

- Fazer snapshot do Droplet antes de reunioes importantes.
- Baixar copia de `./backups` apos cada rodada de testes reais.
- Revisar custo semanalmente no painel DigitalOcean.
- Antes de piloto pago, ativar backup externo em S3/B2/Spaces.
