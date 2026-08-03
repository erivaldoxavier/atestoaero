# Deploy Azure - demo institucional AtestoAero

Este guia sobe a demo publica do AtestoAero em uma VM Linux simples na Azure, mantendo o custo baixo e a arquitetura preparada para apresentacao institucional.

## Decisao recomendada

Use uma VM Ubuntu LTS com Docker Compose:

- Regiao: `Brazil South` para discurso de residencia de dados no Brasil.
- Tamanho inicial: `Standard_B2s` (2 vCPU, 4 GiB RAM).
- Disco: SSD Premium ou Standard SSD com 64 a 80 GiB.
- Portas abertas: `22`, `80`, `443`.
- DNS: `demo.atestoaero.com.br` apontando para o IP publico da VM.

Se a demo ficar pesada durante geracao de PDF ou processamento simultaneo, redimensione para `Standard_B2ms` temporariamente.

## Por que VM simples

Para a primeira demonstracao, a VM evita custo e complexidade de:

- AKS/Kubernetes.
- Azure Database for PostgreSQL.
- Azure Cache/Redis.
- Balanceadores e redes gerenciadas.
- Frontend desacoplado.

O MVP continua com:

- Django + Gunicorn.
- Django-Q worker.
- PostgreSQL em container.
- MinIO em container.
- Caddy com HTTPS automatico.
- Backups locais diarios.

## Criar a VM pela interface Azure

No Azure Portal:

1. Crie um Resource Group: `rg-atestoaero-demo`.
2. Crie uma Virtual Machine Ubuntu LTS.
3. Escolha a regiao `Brazil South`.
4. Escolha o tamanho `Standard_B2s`.
5. Use autenticacao por chave SSH.
6. Libere as portas `SSH`, `HTTP` e `HTTPS`.
7. Crie ou associe um IP publico estatico.

Depois copie o IP publico para configurar o DNS.

## Criar a VM via Azure CLI

Opcionalmente, usando Azure CLI:

```bash
az group create \
  --name rg-atestoaero-demo \
  --location brazilsouth

az vm create \
  --resource-group rg-atestoaero-demo \
  --name vm-atestoaero-demo \
  --image Ubuntu2204 \
  --size Standard_B2s \
  --admin-username azureuser \
  --generate-ssh-keys \
  --public-ip-sku Standard

az vm open-port \
  --resource-group rg-atestoaero-demo \
  --name vm-atestoaero-demo \
  --port 80

az vm open-port \
  --resource-group rg-atestoaero-demo \
  --name vm-atestoaero-demo \
  --port 443
```

## DNS

No Cloudflare:

```text
Tipo: A
Nome: demo
Valor: <IP_PUBLICO_DA_VM_AZURE>
Proxy: DNS only no primeiro deploy
```

Ative o proxy Cloudflare apenas depois que o Caddy emitir o certificado HTTPS.

## Preparar a VM

Conecte por SSH:

```bash
ssh azureuser@<IP_PUBLICO_DA_VM_AZURE>
```

Instale Docker:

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

Saia e entre novamente no SSH para aplicar o grupo `docker`.

## Publicar o AtestoAero

```bash
git clone https://github.com/erivaldoxavier/atestoaero.git
cd atestoaero
cp .env.azure.example .env
```

Gere uma chave Django:

```bash
python3 - <<'PY'
from secrets import token_urlsafe
print(token_urlsafe(64))
PY
```

Edite o `.env`:

```bash
nano .env
```

Troque obrigatoriamente:

- `SECRET_KEY`
- `POSTGRES_PASSWORD`
- `MINIO_ROOT_PASSWORD`
- `CADDY_EMAIL`
- `ALLOWED_HOSTS`, se o dominio mudar
- `ATESTOAERO_PUBLIC_BASE_URL`, se o dominio mudar

Suba os containers:

```bash
docker compose build
docker compose --profile proxy up -d app worker backup-postgres backup-minio caddy
docker compose exec app python manage.py seed_mvp
docker compose exec app python manage.py healthcheck_atestoaero
```

## Validacao institucional

Abra:

```text
https://demo.atestoaero.com.br
```

Login demo:

```text
usuario: demo@atestoaero.com.br
senha: Atesto@2026
```

Teste antes de qualquer reuniao:

- Acesso HTTPS com cadeado.
- Upload do `sample_smartfarm.kml`.
- Dossie Regulatorio do Voo.
- AtestoAero AI Risk visivel no dashboard, detalhe, dossie e pacote JSON.
- Portal publico sem login.
- QR code abrindo no celular fora da rede da empresa.
- Download do PDF.
- Download do pacote regulatorio JSON.
- Healthcheck sem aviso de `DEBUG=true` ou `SECRET_KEY` de desenvolvimento.

## Backup inicial

Os containers `backup-postgres` e `backup-minio` gravam em `./backups`.

Antes de piloto real, configure copia externa para Azure Blob, S3, Backblaze B2 ou outro storage frio. Para a demo institucional, backup local diario ja e suficiente.

## Controle de custo

Para evitar surpresa na Azure:

- Defina alerta de budget mensal.
- Desligue recursos que nao estejam em uso.
- Nao ative banco gerenciado no MVP.
- Nao use AKS.
- Nao aumente a VM sem necessidade.
- Mantenha logs e PDFs de demo com volume controlado.

## Narrativa para reuniao

Use a Azure como argumento de confiabilidade, mas deixe claro que o produto foi desenhado para custo baixo:

```text
O AtestoAero roda hoje em arquitetura Docker simples, com baixo custo operacional,
mas preparado para migrar componentes criticos para servicos gerenciados conforme
o piloto avance para producao regulatoria.
```

